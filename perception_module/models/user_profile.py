"""
用户画像数据模型
"""
from typing import Optional
from pydantic import BaseModel, Field


class PriceRange(BaseModel):
    """价格区间"""
    min: Optional[float] = Field(None, description="最低价格")
    max: Optional[float] = Field(None, description="最高价格")


class UserPreferences(BaseModel):
    """用户偏好设置"""
    default_platforms: list[str] = Field(default_factory=list, description="默认电商平台列表")
    price_range: Optional[PriceRange] = Field(None, description="价格偏好区间")
    favorite_brands: list[str] = Field(default_factory=list, description="偏好品牌列表")


class Demographics(BaseModel):
    """人口统计学信息"""
    age_group: Optional[str] = Field(None, description="年龄段")
    location: Optional[str] = Field(None, description="所在地区")
    gender: Optional[str] = Field(None, description="性别")


class UserProfile(BaseModel):
    """用户画像"""
    user_id: str = Field(..., description="用户唯一标识")
    preferences: UserPreferences = Field(default_factory=UserPreferences, description="用户偏好设置")
    interests: list[str] = Field(default_factory=list, description="用户兴趣标签")
    demographics: Demographics = Field(default_factory=Demographics, description="人口统计学信息")

    # 扩展字段
    vip_level: int = Field(0, description="VIP等级")
    rate_limit_multiplier: float = Field(1.0, description="限流倍率")

    @classmethod
    def get_default_profile(cls, user_id: str) -> "UserProfile":
        """获取默认用户画像"""
        return cls(
            user_id=user_id,
            preferences=UserPreferences(
                default_platforms=["JD", "TMALL", "PDD"],
                price_range=PriceRange(min=0, max=100000)
            )
        )
