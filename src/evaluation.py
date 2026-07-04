"""
评估模块 - RMSE, MAE, Precision@K, Recall@K, F1@K
"""
import numpy as np


def rmse(y_true, y_pred):
    """均方根误差"""
    return np.sqrt(np.mean((y_true - y_pred) ** 2))


def mae(y_true, y_pred):
    """平均绝对误差"""
    return np.mean(np.abs(y_true - y_pred))


def precision_at_k(recommended_items, relevant_items, k=10):
    """
    Precision@K: Top-K推荐中实际相关的比例
    recommended_items: 推荐的物品列表
    relevant_items: 用户实际感兴趣的物品列表（测试集中评分>=3.5的）
    """
    recommended_k = set(recommended_items[:k])
    relevant = set(relevant_items)
    if len(recommended_k) == 0:
        return 0.0
    return len(recommended_k & relevant) / len(recommended_k)


def recall_at_k(recommended_items, relevant_items, k=10):
    """
    Recall@K: 实际感兴趣物品种被推荐的比例
    """
    recommended_k = set(recommended_items[:k])
    relevant = set(relevant_items)
    if len(relevant) == 0:
        return 0.0
    return len(recommended_k & relevant) / len(relevant)


def f1_at_k(precision, recall):
    """F1@K"""
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def hit_rate_at_k(recommended_items, relevant_items, k=10):
    """Hit Rate@K: 推荐列表是否包含至少一个相关物品"""
    recommended_k = set(recommended_items[:k])
    relevant = set(relevant_items)
    return 1.0 if len(recommended_k & relevant) > 0 else 0.0


def ndcg_at_k(recommended_items, relevant_items, k=10):
    """NDCG@K: 归一化折损累计增益"""
    recommended_k = recommended_items[:k]
    relevant = set(relevant_items)

    dcg = 0.0
    for i, item in enumerate(recommended_k):
        if item in relevant:
            dcg += 1.0 / np.log2(i + 2)  # i从0开始，所以+2

    # IDCG: 理想排序下所有相关物品都在前面
    n_rel = min(len(relevant), k)
    idcg = sum(1.0 / np.log2(i + 2) for i in range(n_rel))

    return dcg / idcg if idcg > 0 else 0.0


def evaluate_rating_prediction(y_true, y_pred):
    """评分预测评估"""
    return {
        'RMSE': round(rmse(y_true, y_pred), 4),
        'MAE': round(mae(y_true, y_pred), 4),
    }


def evaluate_ranking(model, test_users, test_data, R, top_k_list=(5, 10, 20)):
    """
    排序推荐评估
    test_users: 测试用户索引列表
    test_data: dict {user_idx: [(item_idx, true_rating), ...]}
    R: 完整评分矩阵 (numpy, NaN=未评分)
    """
    results = {}

    for k in top_k_list:
        precisions = []
        recalls = []
        f1s = []
        hits = []
        ndcgs = []

        for user_idx in test_users:
            # 用户实际感兴趣（评分>=3.5）但未评分的物品（模拟真实推荐场景）
            # 对于评估，我们用测试集数据
            if user_idx not in test_data:
                continue

            test_items = test_data[user_idx]  # [(item_idx, rating), ...]
            relevant = [item for item, r in test_items if r >= 3.5]

            if not relevant:
                continue

            # 获取推荐
            recs = model.recommend(user_idx, top_k=k)
            rec_items = [item for item, _ in recs]

            prec = precision_at_k(rec_items, relevant, k)
            rec = recall_at_k(rec_items, relevant, k)
            f1 = f1_at_k(prec, rec)
            hit = hit_rate_at_k(rec_items, relevant, k)
            ndcg = ndcg_at_k(rec_items, relevant, k)

            precisions.append(prec)
            recalls.append(rec)
            f1s.append(f1)
            hits.append(hit)
            ndcgs.append(ndcg)

        results[f'Precision@{k}'] = round(np.mean(precisions), 4)
        results[f'Recall@{k}'] = round(np.mean(recalls), 4)
        results[f'F1@{k}'] = round(np.mean(f1s), 4)
        results[f'HitRate@{k}'] = round(np.mean(hits), 4)
        results[f'NDCG@{k}'] = round(np.mean(ndcgs), 4)

    return results


def split_train_val_test(ratings_df, users_df, user_idx_map, attr_idx_map,
                          train_ratio=0.8, val_ratio=0.1):
    """
    按用户分层划分数据集
    返回: (train, val, test) 每个是 (user_indices, item_indices, ratings)
    """
    rng = np.random.default_rng(42)
    all_users = users_df['user_id'].unique()

    train_users = set(rng.choice(all_users, size=int(len(all_users) * train_ratio), replace=False))
    remaining = list(set(all_users) - train_users)
    val_users = set(rng.choice(remaining, size=int(len(all_users) * val_ratio), replace=False))
    test_users = set(all_users) - train_users - val_users

    def extract(users_set):
        u, i, r = [], [], []
        for _, row in ratings_df.iterrows():
            uid, aid, rating = row['user_id'], row['attraction_id'], row['rating']
            if uid in users_set and uid in user_idx_map and aid in attr_idx_map:
                u.append(user_idx_map[uid])
                i.append(attr_idx_map[aid])
                r.append(rating)
        return np.array(u), np.array(i), np.array(r)

    return extract(train_users), extract(val_users), extract(test_users), list(test_users)


def compare_algorithms(user_cf, item_cf, ncf_trainer, test_users, test_data, R):
    """对比三种算法的排序推荐质量"""
    results = {}

    print('\n评估 User-CF...')
    results['User-CF'] = evaluate_ranking(user_cf, test_users, test_data, R)

    print('评估 Item-CF...')
    results['Item-CF'] = evaluate_ranking(item_cf, test_users, test_data, R)

    print('评估 NCF...')
    # NCF特殊处理: recommend方法需要用户索引
    ncf_recommender = NCFRecommenderWrapper(ncf_trainer, R)
    results['NCF'] = evaluate_ranking(ncf_recommender, test_users, test_data, R)

    return results


class NCFRecommenderWrapper:
    """NCF Trainer 的推荐接口包装器"""

    def __init__(self, trainer, R):
        self.trainer = trainer
        self.R = R

    def recommend(self, user_idx, top_k=10):
        """推荐Top-K，排除已评分物品"""
        n_items = self.R.shape[1]
        all_items = np.arange(n_items)
        user_arr = np.full(n_items, user_idx, dtype=np.int64)
        scores = self.trainer.predict(user_arr, all_items)

        # 将已评分的设为负无穷
        rated_mask = ~np.isnan(self.R[user_idx])
        scores[rated_mask] = -np.inf

        sorted_idx = np.argsort(-scores)
        return [(int(idx), float(scores[idx])) for idx in sorted_idx[:top_k] if scores[idx] > -np.inf]
