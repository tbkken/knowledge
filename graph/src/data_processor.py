"""
数据预处理模块
"""
import pandas as pd
import re
from typing import Dict, List

class DataProcessor:
    """数据预处理类"""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.df = None

    def load_data(self) -> pd.DataFrame:
        """加载Excel数据"""
        self.df = pd.read_excel(self.file_path)
        print(f"[OK] 加载数据: {len(self.df)} 条记录")
        return self.df

    def clean_data(self) -> pd.DataFrame:
        """数据清洗"""
        # 删除重复记录
        before_count = len(self.df)
        self.df = self.df.drop_duplicates(subset=['product_id'])
        after_count = len(self.df)
        print(f"[OK] 去重: 删除 {before_count - after_count} 条重复记录")

        # 处理缺失值
        self.df['rating'].fillna(self.df['rating'].mean(), inplace=True)
        self.df['stock'].fillna(0, inplace=True)

        # 数据类型转换
        self.df['product_id'] = self.df['product_id'].astype(int)
        self.df['price'] = self.df['price'].astype(int)
        self.df['stock'] = self.df['stock'].astype(int)
        self.df['sales_count'] = self.df['sales_count'].astype(int)
        self.df['rating'] = self.df['rating'].astype(float)

        print("[OK] 数据清洗完成")
        return self.df

    def extract_storage(self, product_name: str) -> str:
        """从产品名称中提取存储容量"""
        storage_pattern = r'(\d+GB|\d+TB)'
        match = re.search(storage_pattern, product_name)
        return match.group(1) if match else "未知"

    def extract_model(self, product_name: str) -> str:
        """提取产品型号"""
        # 移除存储容量和颜色信息
        model = re.sub(r'\d+GB|\d+TB', '', product_name)
        model = re.sub(r'[黑白红蓝绿金银紫粉灰橙][色金银]*', '', model)
        return model.strip()

    def enrich_data(self) -> pd.DataFrame:
        """数据增强"""
        # 提取存储容量
        self.df['storage'] = self.df['product_name'].apply(self.extract_storage)

        # 提取产品型号
        self.df['model'] = self.df['product_name'].apply(self.extract_model)

        print("[OK] 数据增强完成")
        return self.df

    def get_statistics(self) -> Dict:
        """获取数据统计信息"""
        stats = {
            'total_products': len(self.df),
            'categories': self.df['category'].nunique(),
            'brands': self.df['brand'].nunique(),
            'price_range': {
                'min': int(self.df['price'].min()),
                'max': int(self.df['price'].max()),
                'avg': float(self.df['price'].mean())
            },
            'rating_range': {
                'min': float(self.df['rating'].min()),
                'max': float(self.df['rating'].max()),
                'avg': float(self.df['rating'].mean())
            }
        }
        return stats

    def process(self) -> pd.DataFrame:
        """完整处理流程"""
        self.load_data()
        self.clean_data()
        self.enrich_data()
        return self.df
