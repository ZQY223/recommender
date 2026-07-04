"""
基于用户的协同过滤 (User-Based CF)
"""
import numpy as np
from scipy.spatial.distance import cdist
import os


class UserBasedCF:
    """
    基于用户的协同过滤算法:
    1. 计算用户间皮尔逊相关系数 / 余弦相似度矩阵
    2. 选取K个最近邻居
    3. 加权平均预测评分
    """

    def __init__(self, k=40, sim_metric='cosine'):
        self.k = k
        self.sim_metric = sim_metric
        self.R = None           # 评分矩阵 (numpy array)
        self.similarity = None  # 用户相似度矩阵
        self.user_means = None  # 用户平均评分

    def fit(self, ratings_matrix):
        """
        训练: 计算用户相似度矩阵
        ratings_matrix: numpy ndarray, shape=(n_users, n_items), NaN表示未评分
        """
        self.R = ratings_matrix.copy()
        n_users = self.R.shape[0]

        # 用户平均评分（新用户/无评分用户默认3.0）
        self.user_means = np.nanmean(self.R, axis=1)
        self.user_means = np.nan_to_num(self.user_means, nan=3.0)
        self.global_mean = np.nanmean(self.R)

        # 均值中心化
        R_centered = self.R - self.user_means[:, np.newaxis]
        R_centered = np.nan_to_num(R_centered, nan=0.0)

        # 余弦相似度
        self.similarity = 1 - cdist(R_centered, R_centered, metric='cosine')
        # 对角线设为0，避免自己推荐给自己
        np.fill_diagonal(self.similarity, 0)

        # 处理NaN相似度
        self.similarity = np.nan_to_num(self.similarity, nan=0.0)

        print(f'  User-CF 相似度矩阵: {self.similarity.shape}, K={self.k}')

    def predict(self, user_idx, item_idx):
        """预测单个用户对单个物品的评分"""
        sims = self.similarity[user_idx].copy()
        # 忽略未评分该物品的用户
        unrated_mask = np.isnan(self.R[:, item_idx])
        sims[unrated_mask] = 0

        # 取Top-K邻居
        if np.sum(np.abs(sims)) < 1e-10:
            mean = self.user_means[user_idx]
            return mean if not np.isnan(mean) else self.global_mean

        top_k_idx = np.argpartition(-sims, min(self.k, len(sims) - 1))[:self.k]
        top_k_sims = sims[top_k_idx]

        # 过滤相似度为0的邻居
        valid = np.abs(top_k_sims) > 1e-10
        if not np.any(valid):
            return self.user_means[user_idx]

        top_k_sims = top_k_sims[valid]
        top_k_idx = top_k_idx[valid]

        # 加权预测
        ratings = self.R[top_k_idx, item_idx]
        means = self.user_means[top_k_idx]

        # 这些邻居可能也没评分该物品
        valid_r = ~np.isnan(ratings)
        if not np.any(valid_r):
            return self.user_means[user_idx]

        top_k_sims = top_k_sims[valid_r]
        ratings = ratings[valid_r]
        means = means[valid_r]

        pred = self.user_means[user_idx] + \
            np.dot(top_k_sims, ratings - means) / np.sum(np.abs(top_k_sims))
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
        """为用户推荐Top-K个未评分的物品"""
        predictions = self.predict_all(user_idx)
        # 排序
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
