"""
数据预处理模块 - 数据清洗、去重、编码
"""
import pandas as pd
import numpy as np
import os
from sklearn.preprocessing import LabelEncoder


def load_raw_data(data_dir):
    """加载原始数据"""
    users = pd.read_csv(os.path.join(data_dir, 'raw', 'users.csv'))
    attractions = pd.read_csv(os.path.join(data_dir, 'raw', 'attractions.csv'))
    ratings = pd.read_csv(os.path.join(data_dir, 'raw', 'ratings.csv'))
    return users, attractions, ratings


def clean_users(df):
    """清洗用户数据"""
    df = df.copy()
    # 缺失值处理
    df['age'] = df['age'].fillna(df['age'].median())
    df['gender'] = df['gender'].fillna('未知')
    df['city'] = df['city'].fillna('未知')
    # IQR异常值检测年龄
    Q1, Q3 = df['age'].quantile(0.25), df['age'].quantile(0.75)
    IQR = Q3 - Q1
    lo, hi = Q1 - 1.5 * IQR, Q3 + 1.5 * IQR
    df = df[(df['age'] >= lo) & (df['age'] <= hi)]
    # 性别编码
    df['gender_code'] = LabelEncoder().fit_transform(df['gender'])
    # 城市编码
    df['city_code'] = LabelEncoder().fit_transform(df['city'])
    return df


def clean_attractions(df):
    """清洗景点数据"""
    df = df.copy()
    # 缺失值
    df['avg_rating'] = df['avg_rating'].fillna(df['avg_rating'].median())
    df['num_reviews'] = df['num_reviews'].fillna(0)
    df['price_level'] = df['price_level'].fillna(df['price_level'].median())
    df['tags'] = df['tags'].fillna('')
    df['description'] = df['description'].fillna('')
    # 类型编码
    df['type_code'] = LabelEncoder().fit_transform(df['type'])
    # 城市编码
    df['city_code'] = LabelEncoder().fit_transform(df['city'])
    # 去重（基于ID，因数据生成器已保证ID唯一）
    df = df.drop_duplicates(subset=['attraction_id'], keep='first')
    return df


def clean_ratings(df):
    """清洗评分数据"""
    df = df.copy()
    # 缺失值
    df['rating'] = df['rating'].fillna(df['rating'].median())
    # 评分范围过滤
    df = df[(df['rating'] >= 1) & (df['rating'] <= 5)]
    # 去重
    df = df.drop_duplicates(subset=['user_id', 'attraction_id'], keep='first')
    return df


def save_processed_data(users, attractions, ratings, output_dir):
    """保存清洗后的数据"""
    os.makedirs(output_dir, exist_ok=True)
    users.to_csv(os.path.join(output_dir, 'users.csv'), index=False, encoding='utf-8-sig')
    attractions.to_csv(os.path.join(output_dir, 'attractions.csv'), index=False, encoding='utf-8-sig')
    ratings.to_csv(os.path.join(output_dir, 'ratings.csv'), index=False, encoding='utf-8-sig')


def main():
    base_dir = os.path.dirname(os.path.dirname(__file__))
    data_dir = os.path.join(base_dir, 'data')
    output_dir = os.path.join(data_dir, 'processed')

    print('=' * 50)
    print('开始数据预处理...')
    print('=' * 50)

    users, attractions, ratings = load_raw_data(data_dir)
    print(f'原始数据: 用户{len(users)} 景点{len(attractions)} 评分{len(ratings)}')

    users_clean = clean_users(users)
    attractions_clean = clean_attractions(attractions)
    ratings_clean = clean_ratings(ratings)

    # 过滤掉不在用户表和景点表中的评分
    valid_users = set(users_clean['user_id'])
    valid_attrs = set(attractions_clean['attraction_id'])
    ratings_clean = ratings_clean[
        ratings_clean['user_id'].isin(valid_users) &
        ratings_clean['attraction_id'].isin(valid_attrs)
    ]

    print(f'清洗后: 用户{len(users_clean)} 景点{len(attractions_clean)} 评分{len(ratings_clean)}')

    save_processed_data(users_clean, attractions_clean, ratings_clean, output_dir)
    print('预处理完成，输出至 data/processed/')


if __name__ == '__main__':
    main()
