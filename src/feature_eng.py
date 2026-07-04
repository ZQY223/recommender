"""
特征工程模块 - 用户画像构建、文本向量化、降维
"""
import pandas as pd
import numpy as np
import os
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import PCA, TruncatedSVD
from sklearn.preprocessing import LabelEncoder, StandardScaler
from scipy.sparse import csr_matrix


def build_user_features(users_df, ratings_df, attractions_df):
    """
    构建用户特征:
    - 人口统计特征: age, gender_code, city_code
    - 行为偏好特征: 各类型评分均值、评分次数、平均分、评分方差
    - 活跃度特征: 评分跨度天数
    """
    print('构建用户特征...')

    # 合并评分和景点类型
    ratings_with_type = ratings_df.merge(
        attractions_df[['attraction_id', 'type']], on='attraction_id', how='left'
    )

    # 用户整体统计
    user_stats = ratings_with_type.groupby('user_id').agg(
        rating_count=('rating', 'count'),
        rating_mean=('rating', 'mean'),
        rating_std=('rating', 'std'),
        rating_first_date=('rating_date', 'min'),
        rating_last_date=('rating_date', 'max'),
    ).reset_index()
    user_stats['rating_std'] = user_stats['rating_std'].fillna(0)
    user_stats['rating_span_days'] = (
        pd.to_datetime(user_stats['rating_last_date']) -
        pd.to_datetime(user_stats['rating_first_date'])
    ).dt.days

    # 用户对各类景点的评分偏好
    type_prefs = ratings_with_type.groupby(['user_id', 'type']).agg(
        type_rating_mean=('rating', 'mean'),
        type_rating_count=('rating', 'count'),
    ).reset_index()

    # 透视表：用户×类型的平均评分
    type_rating_pivot = type_prefs.pivot_table(
        index='user_id', columns='type', values='type_rating_mean', fill_value=0
    ).reset_index()
    type_count_pivot = type_prefs.pivot_table(
        index='user_id', columns='type', values='type_rating_count', fill_value=0
    ).reset_index()

    # 合并
    user_features = users_df.merge(user_stats, on='user_id', how='left')
    user_features = user_features.merge(type_rating_pivot, on='user_id', how='left', suffixes=('', '_rt'))
    user_features = user_features.merge(type_count_pivot, on='user_id', how='left', suffixes=('', '_cnt'))

    # 填充新用户（无评分记录）
    user_features = user_features.fillna({
        'rating_count': 0, 'rating_mean': 3.0, 'rating_std': 0,
        'rating_span_days': 0,
    })

    return user_features


def build_attraction_features(attractions_df):
    """
    构建景点特征:
    - 类别特征: type_code, city_code
    - 数值特征: avg_rating, num_reviews, price_level
    - 文本特征: tags + description → TF-IDF → PCA(50维)
    """
    print('构建景点特征...')

    # 合并文本
    attractions_df = attractions_df.copy()
    attractions_df['text'] = attractions_df['tags'].fillna('') + ' ' + attractions_df['description'].fillna('')

    # TF-IDF
    tfidf = TfidfVectorizer(max_features=500, min_df=2)
    tfidf_matrix = tfidf.fit_transform(attractions_df['text'])
    print(f'  TF-IDF矩阵: {tfidf_matrix.shape}')

    # PCA降维到50维
    n_components = min(50, tfidf_matrix.shape[0] - 1, tfidf_matrix.shape[1])
    pca = PCA(n_components=n_components, random_state=42)
    text_features = pca.fit_transform(tfidf_matrix.toarray())
    print(f'  PCA降维后: {text_features.shape}')

    # 保存 transformers
    model_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')
    os.makedirs(model_dir, exist_ok=True)
    with open(os.path.join(model_dir, 'tfidf.pkl'), 'wb') as f:
        pickle.dump(tfidf, f)
    with open(os.path.join(model_dir, 'pca.pkl'), 'wb') as f:
        pickle.dump(pca, f)

    return tfidf_matrix, text_features, pca


def build_rating_matrix(ratings_df, users_df, attractions_df):
    """
    构建用户-景点评分矩阵 (稀疏格式)
    同时输出映射字典
    """
    print('构建评分矩阵...')

    user_ids = users_df['user_id'].tolist()
    attr_ids = attractions_df['attraction_id'].tolist()
    user_idx = {uid: i for i, uid in enumerate(user_ids)}
    attr_idx = {aid: i for i, aid in enumerate(attr_ids)}

    rows, cols, vals = [], [], []
    for _, r in ratings_df.iterrows():
        if r['user_id'] in user_idx and r['attraction_id'] in attr_idx:
            rows.append(user_idx[r['user_id']])
            cols.append(attr_idx[r['attraction_id']])
            vals.append(r['rating'])

    R = csr_matrix((vals, (rows, cols)), shape=(len(user_ids), len(attr_ids)))
    sparsity = 1 - R.nnz / (len(user_ids) * len(attr_ids))
    print(f'  评分矩阵: {R.shape}, 非零元素: {R.nnz}, 稀疏度: {sparsity:.4f}')

    # SVD降维
    n_components = min(20, min(R.shape) - 1)
    svd = TruncatedSVD(n_components=n_components, random_state=42)
    R_dense = R.toarray().astype(np.float32)
    R_dense[R_dense == 0] = np.nan
    # 均值填充
    col_means = np.nanmean(R_dense, axis=0)
    R_filled = np.where(np.isnan(R_dense), np.tile(col_means, (R_dense.shape[0], 1)), R_dense)
    R_svd = svd.fit_transform(R_filled)
    print(f'  SVD降维: {R_svd.shape}')

    # 保存
    model_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')
    with open(os.path.join(model_dir, 'svd.pkl'), 'wb') as f:
        pickle.dump(svd, f)

    return R, user_idx, attr_idx, R_svd


def main():
    base_dir = os.path.dirname(os.path.dirname(__file__))
    data_dir = os.path.join(base_dir, 'data', 'processed')

    print('=' * 50)
    print('开始特征工程...')
    print('=' * 50)

    users = pd.read_csv(os.path.join(data_dir, 'users.csv'))
    attractions = pd.read_csv(os.path.join(data_dir, 'attractions.csv'))
    ratings = pd.read_csv(os.path.join(data_dir, 'ratings.csv'))

    # 构建特征
    user_features = build_user_features(users, ratings, attractions)
    tfidf_matrix, text_features, pca = build_attraction_features(attractions)
    R, user_idx, attr_idx, R_svd = build_rating_matrix(ratings, users, attractions)

    # 构造数值特征矩阵 (供NCF辅助使用)
    feature_cols = ['age', 'gender_code', 'city_code', 'rating_count', 'rating_mean', 'rating_std']
    feature_cols = [c for c in feature_cols if c in user_features.columns]
    user_num_feat = user_features[feature_cols].fillna(0).values.astype(np.float32)

    attr_num_cols = ['type_code', 'city_code', 'avg_rating', 'num_reviews', 'price_level']
    attr_num_cols = [c for c in attr_num_cols if c in attractions.columns]
    attr_num_feat = attractions[attr_num_cols].fillna(0).values.astype(np.float32)

    # 保存特征
    features_dir = os.path.join(base_dir, 'data', 'features')
    os.makedirs(features_dir, exist_ok=True)
    np.save(os.path.join(features_dir, 'user_num_feat.npy'), user_num_feat)
    np.save(os.path.join(features_dir, 'attr_num_feat.npy'), attr_num_feat)
    np.save(os.path.join(features_dir, 'text_features.npy'), text_features.astype(np.float32))
    np.save(os.path.join(features_dir, 'R_svd.npy'), R_svd.astype(np.float32))

    # 保存评分矩阵和映射
    import scipy.sparse
    scipy.sparse.save_npz(os.path.join(features_dir, 'R.npz'), R)
    import json
    with open(os.path.join(features_dir, 'user_idx.json'), 'w') as f:
        json.dump(user_idx, f)
    with open(os.path.join(features_dir, 'attr_idx.json'), 'w') as f:
        json.dump(attr_idx, f)

    print('特征工程完成，输出至 data/features/')


if __name__ == '__main__':
    main()
