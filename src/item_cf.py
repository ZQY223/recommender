"""
基于物品的协同过滤 (Item-Based CF)
"""
import numpy as np
from scipy.spatial.distance import cdist
import os


class ItemBasedCF:
    """
    基于物品的协同过滤算法:
    1. 计算物品间调整余弦相似度(含共同用户惩罚项)
    2. 基于用户历史评分加权推荐相似物品
    """

    def __init__(self, k=30, min_common=5):
        self.k = k
        self.min_common = min_common   # 最小共同评分用户数
        self.R = None
        self.similarity = None          # 物品相似度矩阵
        self.item_means = None

    def fit(self, ratings_matrix):
        """
        ratings_matrix: numpy ndarray, shape=(n_users, n_items), NaN=未评分
        """
        self.R = ratings_matrix.copy()
        n_items = self.R.shape[1]

        self.item_means = np.nanmean(self.R, axis=0)

        # 均值中心化（列方向）
        R_centered = self.R - self.item_means[np.newaxis, :]
        R_centered = np.nan_to_num(R_centered, nan=0.0)

        # 余弦相似度（物品×物品）
        # cdist 对列计算，需要转置
        self.similarity = 1 - cdist(R_centered.T, R_centered.T, metric='cosine')
        np.fill_diagonal(self.similarity, 0)
        self.similarity = np.nan_to_num(self.similarity, nan=0.0)

        # 调整：乘以共同评分用户数惩罚项
        common_users = self._compute_common_users()
        penalty = np.minimum(common_users, 50) / 50.0
        self.similarity = self.similarity * penalty

        # 对角线恢复（不需要但保留）
        np.fill_diagonal(self.similarity, 0)

        print(f'  Item-CF 相似度矩阵: {self.similarity.shape}, K={self.k}')

    def _compute_common_users(self):
        """计算物品对之间的共同评分用户数"""
        n_items = self.R.shape[1]
        common = np.zeros((n_items, n_items))

        # 评分标记矩阵
        rated = ~np.isnan(self.R)

        for i in range(n_items):
            # 共同用户数 = (rated[:, i] & rated[:, j]).sum()
            # 用矩阵乘法加速: rated.T @ rated
            pass

        # 高效的矩阵乘法方式
        rated = (~np.isnan(self.R)).astype(np.float32)
        common = rated.T @ rated

        return common

    def predict(self, user_idx, item_idx):
        """预测评分"""
        user_ratings = self.R[user_idx]

        # 用户已评分的物品
        rated_items = np.where(~np.isnan(user_ratings))[0]
        if len(rated_items) == 0:
            return 3.0  # 默认评分

        # 选取与目标物品最相似的K个已评分物品
        sims = self.similarity[item_idx, rated_items]
        # 过滤低相似度
        valid = sims > 1e-10
        if not np.any(valid):
            return self.item_means[item_idx]

        sims = sims[valid]
        rated = rated_items[valid]
        ratings = user_ratings[rated]
        item_means_rated = self.item_means[rated]

        # 加权：sim * (rating - item_mean)
        numerator = np.dot(sims, ratings - item_means_rated)
        denominator = np.sum(np.abs(sims))

        if denominator < 1e-10:
            return self.item_means[item_idx]

        pred = self.item_means[item_idx] + numerator / denominator
        return np.clip(pred, 1.0, 5.0)

    def predict_all(self, user_idx):
        """预测用户对所有未评分物品的评分"""
        n_items = self.R.shape[1]
        predictions = np.full(n_items, np.nan)
        for j in range(n_items):
            if np.isnan(self.R[user_idx, j]):
                predictions[j] = self.predict(user_idx, j)
        return predictions

    def recommend(self, user_idx, top_k=10):
        predictions = self.predict_all(user_idx)
        item_scores = [(j, predictions[j]) for j in range(len(predictions)) if not np.isnan(predictions[j])]
        item_scores.sort(key=lambda x: x[1], reverse=True)
        return item_scores[:top_k]

    def save(self, path):
        import pickle
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump(self, f)

    @staticmethod
    def load(path):
        import pickle
        with open(path, 'rb') as f:
            return pickle.load(f)
