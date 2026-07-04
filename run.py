"""
智慧旅游推荐系统 - 一键启动入口
执行流程: 生成数据 → 预处理 → 特征工程 → 训练模型 → 评估 → 启动Web
"""
import os
import sys
import argparse

# 切换工作目录到项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(PROJECT_ROOT)
sys.path.insert(0, os.path.join(PROJECT_ROOT, 'src'))


def step1_generate_data():
    """Step 1: 生成合成数据集"""
    print('\n' + '█' * 60)
    print('Step 1/5: 生成合成数据集')
    print('█' * 60)
    from src.data_generator import main
    main()


def step2_preprocess():
    """Step 2: 数据预处理"""
    print('\n' + '█' * 60)
    print('Step 2/5: 数据预处理')
    print('█' * 60)
    from src.preprocess import main
    main()


def step3_feature_engineering():
    """Step 3: 特征工程"""
    print('\n' + '█' * 60)
    print('Step 3/5: 特征工程')
    print('█' * 60)
    from src.feature_eng import main
    main()


def step4_train_and_evaluate():
    """Step 4: 训练推荐模型并评估"""
    print('\n' + '█' * 60)
    print('Step 4/5: 训练模型并评估')
    print('█' * 60)

    import numpy as np
    import pandas as pd
    import json
    import scipy.sparse
    from src.user_cf import UserBasedCF
    from src.item_cf import ItemBasedCF
    from src.ncf import NCFTrainer
    from src.evaluation import (
        evaluate_rating_prediction, evaluate_ranking,
        NCFRecommenderWrapper, split_train_val_test,
    )

    # 加载数据
    data_dir = os.path.join(PROJECT_ROOT, 'data')
    features_dir = os.path.join(data_dir, 'features')
    models_dir = os.path.join(PROJECT_ROOT, 'models')
    os.makedirs(models_dir, exist_ok=True)

    users = pd.read_csv(os.path.join(data_dir, 'processed', 'users.csv'))
    attractions = pd.read_csv(os.path.join(data_dir, 'processed', 'attractions.csv'))
    ratings = pd.read_csv(os.path.join(data_dir, 'processed', 'ratings.csv'))

    with open(os.path.join(features_dir, 'user_idx.json'), 'r') as f:
        user_idx_map = json.load(f)
    with open(os.path.join(features_dir, 'attr_idx.json'), 'r') as f:
        attr_idx_map = json.load(f)

    # 加载评分矩阵
    R_sparse = scipy.sparse.load_npz(os.path.join(features_dir, 'R.npz'))
    R = R_sparse.toarray().astype(np.float64)
    R[R == 0] = np.nan
    print(f'评分矩阵: {R.shape}, 稀疏度: {1 - R_sparse.nnz / (R.shape[0] * R.shape[1]):.4f}')

    # 划分数据集
    train, val, test, test_users = split_train_val_test(
        ratings, users, user_idx_map, attr_idx_map,
        train_ratio=0.8, val_ratio=0.1
    )
    print(f'训练集: {len(train[0])}条, 验证集: {len(val[0])}条, 测试集: {len(test[0])}条')
    print(f'测试用户数: {len(test_users)}')

    # 构建训练用的评分矩阵（训练集+验证集填充）
    R_train = np.full(R.shape, np.nan)
    for u, i, r in zip(train[0], train[1], train[2]):
        R_train[u, i] = r
    for u, i, r in zip(val[0], val[1], val[2]):
        R_train[u, i] = r

    results_summary = {}

    # ---- User-CF ----
    print('\n--- 训练 User-CF ---')
    user_cf = UserBasedCF(k=40)
    user_cf.fit(R_train)
    user_cf.save(os.path.join(models_dir, 'user_cf.pkl'))

    # 评估评分预测
    test_preds = []
    test_trues = []
    for u, i, r in zip(test[0], test[1], test[2]):
        pred = user_cf.predict(int(u), int(i))
        if not np.isnan(pred):
            test_preds.append(pred)
            test_trues.append(r)
    user_cf_rating = evaluate_rating_prediction(np.array(test_trues), np.array(test_preds))
    print(f'  User-CF: RMSE={user_cf_rating["RMSE"]}, MAE={user_cf_rating["MAE"]}')

    # ---- Item-CF ----
    print('\n--- 训练 Item-CF ---')
    item_cf = ItemBasedCF(k=30)
    item_cf.fit(R_train)
    item_cf.save(os.path.join(models_dir, 'item_cf.pkl'))

    test_preds = []
    test_trues = []
    for u, i, r in zip(test[0], test[1], test[2]):
        pred = item_cf.predict(int(u), int(i))
        if not np.isnan(pred):
            test_preds.append(pred)
            test_trues.append(r)
    item_cf_rating = evaluate_rating_prediction(np.array(test_trues), np.array(test_preds))
    print(f'  Item-CF: RMSE={item_cf_rating["RMSE"]}, MAE={item_cf_rating["MAE"]}')

    # ---- NCF ----
    print('\n--- 训练 NCF ---')
    ncf = NCFTrainer(
        num_users=R.shape[0], num_items=R.shape[1],
        embed_dim=64, mlp_layers=(128, 64, 32), dropout=0.2,
        lr=0.001, weight_decay=1e-5,
    )
    ncf.train(train_data=train, val_data=val, epochs=50, batch_size=256, patience=5)
    ncf.save(os.path.join(models_dir, 'ncf.pt'))

    ncf_test_mse = ncf.evaluate(test[0], test[1], test[2])
    ncf_rmse = np.sqrt(ncf_test_mse)
    ncf_mae_val = np.mean(np.abs(ncf.predict(test[0], test[1]) - test[2]))
    ncf_rating = {'RMSE': round(ncf_rmse, 4), 'MAE': round(float(ncf_mae_val), 4)}
    print(f'  NCF: RMSE={ncf_rating["RMSE"]}, MAE={ncf_rating["MAE"]}')

    # ---- 排序推荐评估 ----
    print('\n--- 排序推荐评估 ---')
    # 构建测试数据字典
    test_data = {}
    for u, i, r in zip(test[0], test[1], test[2]):
        u, i = int(u), int(i)
        if u not in test_data:
            test_data[u] = []
        test_data[u].append((i, r))

    # 处理test_users中的索引（test_users是user_id字符串列表，需转换为整数索引）
    test_users_int = [user_idx_map[u] for u in test_users if u in user_idx_map and user_idx_map[u] < R.shape[0]]

    ncf_wrapper = NCFRecommenderWrapper(ncf, R_train)  # 用训练矩阵排除已评分物品

    rank_user_cf = evaluate_ranking(user_cf, test_users_int, test_data, R)
    rank_item_cf = evaluate_ranking(item_cf, test_users_int, test_data, R)
    rank_ncf = evaluate_ranking(ncf_wrapper, test_users_int, test_data, R)

    print(f'\n  {"指标":<15} {"User-CF":>10} {"Item-CF":>10} {"NCF":>10}')
    print('  ' + '-' * 47)
    for metric in ['Precision@5', 'Recall@5', 'F1@5', 'Precision@10', 'Recall@10', 'F1@10', 'NDCG@10']:
        u = rank_user_cf.get(metric, 0)
        i = rank_item_cf.get(metric, 0)
        n = rank_ncf.get(metric, 0)
        print(f'  {metric:<15} {u:>10.4f} {i:>10.4f} {n:>10.4f}')

    # 汇总结果
    results_summary['User-CF'] = {**user_cf_rating, **rank_user_cf}
    results_summary['Item-CF'] = {**item_cf_rating, **rank_item_cf}
    results_summary['NCF'] = {**ncf_rating, **rank_ncf}

    # 保存评估结果
    with open(os.path.join(models_dir, 'evaluation.json'), 'w', encoding='utf-8') as f:
        json.dump(results_summary, f, ensure_ascii=False, indent=2)
    print(f'\n评估结果已保存至 models/evaluation.json')

    return results_summary


def step5_start_web():
    """Step 5: 启动Web应用"""
    print('\n' + '█' * 60)
    print('Step 5/5: 启动Web应用')
    print('█' * 60)

    from src.app import create_app
    app = create_app()

    print('\n' + '=' * 60)
    print('  智慧旅游推荐系统已启动！')
    print('  浏览器访问: http://127.0.0.1:5000')
    print('=' * 60 + '\n')

    app.run(debug=False, host='0.0.0.0', port=5000)


def main():
    parser = argparse.ArgumentParser(description='智慧旅游推荐系统')
    parser.add_argument('--skip-data', action='store_true', help='跳过数据生成（已有数据时）')
    parser.add_argument('--skip-train', action='store_true', help='跳过模型训练（已有模型时）')
    parser.add_argument('--web-only', action='store_true', help='仅启动Web应用')
    args = parser.parse_args()

    print('\n' + '=' * 60)
    print('           智慧旅游推荐系统')
    print('    Smart Tourism Recommendation System')
    print('=' * 60)

    if args.web_only:
        step5_start_web()
        return

    if not args.skip_data:
        step1_generate_data()
        step2_preprocess()
        step3_feature_engineering()

    if not args.skip_train:
        step4_train_and_evaluate()

    step5_start_web()


if __name__ == '__main__':
    main()
