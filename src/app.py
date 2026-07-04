"""
Flask Web 应用 - 智慧旅游推荐系统
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, render_template, request, jsonify
import pandas as pd
import numpy as np
import json
import pickle

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates'),
    static_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static')
)

# ============================================================
# 全局变量：启动时加载
# ============================================================
DATA = {}
MODELS = {}
CONFIG = {}

TEMPLATES_AUTO_RELOAD = True


def load_all():
    """加载数据、模型和配置"""
    base_dir = os.path.dirname(os.path.dirname(__file__))
    processed_dir = os.path.join(base_dir, 'data', 'processed')
    features_dir = os.path.join(base_dir, 'data', 'features')
    models_dir = os.path.join(base_dir, 'models')

    # 加载数据
    for name in ['users', 'attractions', 'ratings']:
        path = os.path.join(processed_dir, f'{name}.csv')
        if os.path.exists(path):
            DATA[name] = pd.read_csv(path)
            print(f'加载 {name}: {len(DATA[name])} 条')

    # 加载映射
    with open(os.path.join(features_dir, 'user_idx.json'), 'r') as f:
        DATA['user_idx'] = json.load(f)
    with open(os.path.join(features_dir, 'attr_idx.json'), 'r') as f:
        DATA['attr_idx'] = json.load(f)
    # 反向映射
    DATA['idx_to_user'] = {v: k for k, v in DATA['user_idx'].items()}
    DATA['idx_to_attr'] = {v: k for k, v in DATA['attr_idx'].items()}

    # 加载模型
    for algo in ['user_cf', 'item_cf']:
        path = os.path.join(models_dir, f'{algo}.pkl')
        if os.path.exists(path):
            with open(path, 'rb') as f:
                MODELS[algo] = pickle.load(f)
            print(f'加载 {algo} 模型')

    # 加载评估结果
    eval_path = os.path.join(models_dir, 'evaluation.json')
    if os.path.exists(eval_path):
        with open(eval_path, 'r', encoding='utf-8') as f:
            CONFIG['evaluation'] = json.load(f)
    else:
        CONFIG['evaluation'] = {}

    print('所有数据加载完成')


# ============================================================
# 路由
# ============================================================
@app.route('/')
def index():
    """首页：数据统计概览"""
    stats = {}
    if 'users' in DATA:
        stats['n_users'] = len(DATA['users'])
        stats['n_attractions'] = len(DATA['attractions'])
        stats['n_ratings'] = len(DATA['ratings'])
        stats['sparsity'] = round(1 - len(DATA['ratings']) /
                                   (len(DATA['users']) * len(DATA['attractions'])), 4)

        # 景点类型分布
        type_dist = DATA['attractions']['type'].value_counts().to_dict()
        stats['type_labels'] = list(type_dist.keys())
        stats['type_counts'] = list(type_dist.values())

        # 评分分布
        rating_dist = DATA['ratings']['rating'].value_counts().sort_index().to_dict()
        stats['rating_labels'] = [int(k) for k in rating_dist.keys()]
        stats['rating_counts'] = [int(v) for v in rating_dist.values()]

        # 景点平均分分布
        avg_ratings = DATA['attractions']['avg_rating']
        bins = ['3.0-3.4', '3.5-3.9', '4.0-4.4', '4.5-4.9', '5.0']
        counts = [
            int(((avg_ratings >= 3.0) & (avg_ratings < 3.5)).sum()),
            int(((avg_ratings >= 3.5) & (avg_ratings < 4.0)).sum()),
            int(((avg_ratings >= 4.0) & (avg_ratings < 4.5)).sum()),
            int(((avg_ratings >= 4.5) & (avg_ratings < 5.0)).sum()),
            int((avg_ratings == 5.0).sum()),
        ]
        stats['avg_bins'] = bins
        stats['avg_counts'] = counts

    return render_template('index.html', stats=stats)


@app.route('/recommend')
def recommend_page():
    """推荐页面"""
    users_list = []
    if 'users' in DATA:
        users_list = DATA['users'][['user_id', 'age', 'gender', 'city']].head(100).to_dict('records')

    algorithms = ['user_cf', 'item_cf', 'ncf']
    return render_template('recommend.html', users=users_list, algorithms=algorithms)


@app.route('/api/recommend', methods=['POST'])
def api_recommend():
    """推荐API"""
    data = request.get_json()
    user_id = data.get('user_id', '')
    algorithm = data.get('algorithm', 'ncf')
    top_k = int(data.get('top_k', 10))

    if user_id not in DATA.get('user_idx', {}):
        return jsonify({'error': '用户不存在'}), 400

    user_idx = DATA['user_idx'][user_id]
    attr_idx_map = DATA['idx_to_attr']

    try:
        if algorithm == 'ncf':
            # NCF特殊处理
            from ncf import NCFTrainer
            import torch
            model_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models', 'ncf.pt')
            if not os.path.exists(model_path):
                return jsonify({'error': 'NCF模型未找到，请先训练'}), 400

            R_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'features', 'R.npz')
            import scipy.sparse
            R = scipy.sparse.load_npz(R_path).toarray().astype(np.float64)
            R[R == 0] = np.nan
            n_users, n_items = R.shape

            trainer = NCFTrainer(n_users, n_items)
            trainer.load(model_path)
            trainer.model.eval()

            # 预测所有未评分物品
            rated_mask = ~np.isnan(R[user_idx])
            all_items = np.arange(n_items)
            user_arr = np.full(n_items, user_idx, dtype=np.int64)
            scores = trainer.predict(user_arr, all_items)
            scores[rated_mask] = -np.inf
            sorted_idx = np.argsort(-scores)[:top_k]

            results = []
            for idx in sorted_idx:
                if scores[idx] > -np.inf:
                    aid = attr_idx_map[str(idx)] if str(idx) in attr_idx_map else attr_idx_map.get(idx)
                    if aid:
                        attr_row = DATA['attractions'][DATA['attractions']['attraction_id'] == aid]
                        if len(attr_row) > 0:
                            r = attr_row.iloc[0]
                            results.append({
                                'attraction_id': aid,
                                'name': r['name'],
                                'type': r['type'],
                                'city': r['city'],
                                'avg_rating': float(r['avg_rating']),
                                'pred_score': round(float(scores[idx]), 2),
                                'tags': r.get('tags', ''),
                            })
        else:
            # User-CF 或 Item-CF
            model = MODELS.get(algorithm)
            if model is None:
                return jsonify({'error': f'模型 {algorithm} 未加载'}), 400

            recs = model.recommend(user_idx, top_k=top_k)
            results = []
            for item_idx, score in recs:
                aid = attr_idx_map.get(str(item_idx)) or attr_idx_map.get(item_idx)
                if aid:
                    attr_row = DATA['attractions'][DATA['attractions']['attraction_id'] == aid]
                    if len(attr_row) > 0:
                        r = attr_row.iloc[0]
                        results.append({
                            'attraction_id': aid,
                            'name': r['name'],
                            'type': r['type'],
                            'city': r['city'],
                            'avg_rating': float(r['avg_rating']),
                            'pred_score': round(float(score), 2),
                            'tags': r.get('tags', ''),
                        })

        # 填充到top_k
        if len(results) < top_k:
            # 用高评分景点补充
            existing_ids = {r['attraction_id'] for r in results}
            # 用户已评分的景点
            user_rated = set()
            if 'ratings' in DATA:
                user_rated = set(DATA['ratings'][DATA['ratings']['user_id'] == user_id]['attraction_id'])
            exclude = existing_ids | user_rated
            top_rated = DATA['attractions'][~DATA['attractions']['attraction_id'].isin(exclude)] \
                .nlargest(top_k - len(results), 'avg_rating')
            for _, r in top_rated.iterrows():
                results.append({
                    'attraction_id': r['attraction_id'],
                    'name': r['name'],
                    'type': r['type'],
                    'city': r['city'],
                    'avg_rating': float(r['avg_rating']),
                    'pred_score': round(float(r['avg_rating']), 2),
                    'tags': r.get('tags', ''),
                })

        return jsonify({'results': results[:top_k]})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/compare')
def compare_page():
    """算法对比页面"""
    evaluation = CONFIG.get('evaluation', {})

    # 预处理: 整理表格行数据和最优算法
    table_rows = []
    chart_data = {}

    if evaluation:
        algos = list(evaluation.keys())
        all_metrics = ['RMSE', 'MAE',
                       'Precision@5', 'Recall@5', 'F1@5',
                       'Precision@10', 'Recall@10', 'F1@10',
                       'Precision@20', 'Recall@20', 'F1@20',
                       'HitRate@10', 'NDCG@10']

        for metric in all_metrics:
            if metric not in list(evaluation.values())[0]:
                continue
            values = []
            for algo in algos:
                values.append(evaluation[algo].get(metric, '-'))

            # 找最优(越低越好 for RMSE/MAE, 越高越好 for others)
            vals_numeric = [v for v in values if isinstance(v, (int, float))]
            if vals_numeric and metric in ('RMSE', 'MAE'):
                best_val = min(vals_numeric)
                best_idx = [i for i, v in enumerate(values) if v == best_val]
                best_algo = ', '.join([algos[i] for i in best_idx])
            elif vals_numeric:
                best_val = max(vals_numeric)
                best_idx = [i for i, v in enumerate(values) if v == best_val]
                best_algo = ', '.join([algos[i] for i in best_idx])
            else:
                best_algo = '-'

            table_rows.append({
                'metric': metric,
                'vals': values,
                'best': best_algo,
                'is_section': metric in ('RMSE', 'Precision@5'),
                'section': '评分预测指标' if metric == 'RMSE' else ('排序推荐质量' if metric == 'Precision@5' else ''),
            })

        for k in ['Precision@10', 'Recall@10', 'F1@10', 'RMSE']:
            if k in evaluation[algos[0]] if algos else False:
                chart_data[k] = {
                    'labels': algos,
                    'values': [evaluation[algo].get(k, 0) for algo in algos],
                }

    return render_template('compare.html', evaluation=evaluation,
                           table_rows=table_rows, chart_data=chart_data,
                           algorithms=list(evaluation.keys()))


# ============================================================
# 启动
# ============================================================
def create_app():
    load_all()
    return app


if __name__ == '__main__':
    load_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
