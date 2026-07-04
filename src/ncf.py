"""
神经协同过滤 (Neural Collaborative Filtering, NCF)
基于 PyTorch 实现，GMF + MLP 双分支架构
"""
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import numpy as np
import os


# ============================================================
# 模型定义
# ============================================================
class NCF(nn.Module):
    """GMF + MLP 融合架构"""

    def __init__(self, num_users, num_items, embed_dim=64,
                 mlp_layers=(128, 64, 32), dropout=0.2):
        super().__init__()

        self.embed_dim = embed_dim

        # 嵌入层
        self.user_embed_mlp = nn.Embedding(num_users, embed_dim)
        self.item_embed_mlp = nn.Embedding(num_items, embed_dim)
        self.user_embed_gmf = nn.Embedding(num_users, embed_dim)
        self.item_embed_gmf = nn.Embedding(num_items, embed_dim)

        # GMF 分支输出
        self.gmf_out = nn.Linear(embed_dim, 1, bias=False)

        # MLP 分支
        mlp_modules = []
        input_dim = embed_dim * 2  # 拼接用户和物品嵌入
        for dim in mlp_layers:
            mlp_modules.append(nn.Linear(input_dim, dim))
            mlp_modules.append(nn.ReLU())
            mlp_modules.append(nn.Dropout(dropout))
            input_dim = dim
        self.mlp = nn.Sequential(*mlp_modules)

        # 融合输出层
        self.output = nn.Linear(mlp_layers[-1] + embed_dim, 1)

        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, nn.Embedding):
                nn.init.normal_(m.weight, std=0.01)

    def forward(self, user_ids, item_ids):
        # GMF: 逐元素乘积
        u_emb_gmf = self.user_embed_gmf(user_ids)
        i_emb_gmf = self.item_embed_gmf(item_ids)
        gmf_vec = u_emb_gmf * i_emb_gmf

        # MLP: 拼接
        u_emb_mlp = self.user_embed_mlp(user_ids)
        i_emb_mlp = self.item_embed_mlp(item_ids)
        mlp_vec = self.mlp(torch.cat([u_emb_mlp, i_emb_mlp], dim=-1))

        # 融合
        pred = self.output(torch.cat([gmf_vec, mlp_vec], dim=-1))
        return pred.squeeze()


# ============================================================
# 数据集
# ============================================================
class RatingDataset(Dataset):
    """评分数据集"""

    def __init__(self, user_ids, item_ids, ratings):
        self.user_ids = torch.LongTensor(user_ids)
        self.item_ids = torch.LongTensor(item_ids)
        self.ratings = torch.FloatTensor(ratings)

    def __len__(self):
        return len(self.ratings)

    def __getitem__(self, idx):
        return self.user_ids[idx], self.item_ids[idx], self.ratings[idx]


# ============================================================
# 训练器
# ============================================================
class NCFTrainer:
    """NCF 模型训练与评估"""

    def __init__(self, num_users, num_items, embed_dim=64,
                 mlp_layers=(128, 64, 32), dropout=0.2,
                 lr=0.001, weight_decay=1e-5,
                 device=None):
        self.num_users = num_users
        self.num_items = num_items
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')

        self.model = NCF(num_users, num_items, embed_dim, mlp_layers, dropout)
        self.model.to(self.device)

        self.optimizer = optim.Adam(self.model.parameters(), lr=lr, weight_decay=weight_decay)
        self.criterion = nn.MSELoss()

    def train(self, train_data, val_data=None, epochs=50, batch_size=256, patience=5):
        """
        train_data: tuple of (user_ids, item_ids, ratings)
        """
        train_dataset = RatingDataset(*train_data)
        train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)

        history = {'train_loss': [], 'val_loss': []}
        best_val_loss = float('inf')
        patience_counter = 0

        for epoch in range(epochs):
            self.model.train()
            total_loss = 0
            for u, i, r in train_loader:
                u, i, r = u.to(self.device), i.to(self.device), r.to(self.device)

                self.optimizer.zero_grad()
                preds = self.model(u, i)
                loss = self.criterion(preds, r)
                loss.backward()
                self.optimizer.step()

                total_loss += loss.item() * len(u)

            avg_train_loss = total_loss / len(train_dataset)
            history['train_loss'].append(avg_train_loss)

            # 验证
            if val_data is not None:
                val_loss = self.evaluate(val_data[0], val_data[1], val_data[2],
                                         batch_size=batch_size)
                history['val_loss'].append(val_loss)

                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    patience_counter = 0
                    # 保存最佳模型
                    self.best_model_state = {
                        k: v.cpu().clone() for k, v in self.model.state_dict().items()
                    }
                else:
                    patience_counter += 1

                if (epoch + 1) % 10 == 0:
                    print(f'  Epoch {epoch+1}/{epochs}: train_loss={avg_train_loss:.4f}, val_loss={val_loss:.4f}')

                if patience_counter >= patience:
                    print(f'  早停于 epoch {epoch+1}')
                    break
            else:
                if (epoch + 1) % 10 == 0:
                    print(f'  Epoch {epoch+1}/{epochs}: train_loss={avg_train_loss:.4f}')

        # 恢复最佳模型
        if val_data is not None and hasattr(self, 'best_model_state'):
            self.model.load_state_dict(self.best_model_state)

        return history

    def evaluate(self, user_ids, item_ids, ratings, batch_size=1024):
        """计算MSE损失"""
        self.model.eval()
        dataset = RatingDataset(user_ids, item_ids, ratings)
        loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)

        total_se = 0
        with torch.no_grad():
            for u, i, r in loader:
                u, i, r = u.to(self.device), i.to(self.device), r.to(self.device)
                preds = self.model(u, i)
                total_se += ((preds - r) ** 2).sum().item()

        return total_se / len(ratings)

    def predict(self, user_ids, item_ids, batch_size=1024):
        """批量预测评分"""
        self.model.eval()
        # 确保是numpy array
        if isinstance(user_ids, list):
            user_ids = np.array(user_ids)
        if isinstance(item_ids, list):
            item_ids = np.array(item_ids)

        dataset = RatingDataset(user_ids, item_ids, np.zeros_like(user_ids, dtype=np.float32))
        loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)

        predictions = []
        with torch.no_grad():
            for u, i, _ in loader:
                u, i = u.to(self.device), i.to(self.device)
                preds = self.model(u, i)
                predictions.append(preds.cpu().numpy())

        return np.concatenate(predictions)

    def recommend(self, user_idx, top_k=10, batch_size=256):
        """为用户推荐Top-K个未评分的物品（需要配合评分矩阵使用）"""
        # 生成所有候选物品
        all_items = np.arange(self.num_items)
        user_arr = np.full(self.num_items, user_idx, dtype=np.int64)

        scores = self.predict(user_arr, all_items, batch_size=batch_size)
        # 按预测评分排序
        sorted_idx = np.argsort(-scores)  # 降序
        return [(int(idx), float(scores[idx])) for idx in sorted_idx[:top_k]]

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'num_users': self.num_users,
            'num_items': self.num_items,
        }, path)

    def load(self, path):
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.to(self.device)
        self.model.eval()


def train_and_evaluate_ncf(R, train_ratings, val_ratings, test_ratings, save_path=None):
    """
    完整训练流程
    R: 评分矩阵 (numpy array, NaN=未评分)
    train/val/test: (user_indices, item_indices, ratings)
    """
    num_users, num_items = R.shape

    print('训练 NCF 模型...')
    trainer = NCFTrainer(
        num_users=num_users,
        num_items=num_items,
        embed_dim=64,
        mlp_layers=(128, 64, 32),
        dropout=0.2,
        lr=0.001,
        weight_decay=1e-5,
    )

    history = trainer.train(
        train_data=train_ratings,
        val_data=val_ratings,
        epochs=50,
        batch_size=256,
        patience=5,
    )

    # 测试集评估
    test_mse = trainer.evaluate(test_ratings[0], test_ratings[1], test_ratings[2])
    test_rmse = np.sqrt(test_mse)
    print(f'  NCF Test RMSE: {test_rmse:.4f}')

    if save_path:
        trainer.save(save_path)
        print(f'  模型保存至: {save_path}')

    return trainer, history, test_rmse
