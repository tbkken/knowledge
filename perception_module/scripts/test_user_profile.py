"""
测试用户画像加载功能
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from perception_module.services.mysql_client import MySQLClient

def test_user_profile():
    """测试用户画像加载"""
    print("=" * 60)
    print("用户画像加载测试")
    print("=" * 60)

    # 初始化MySQL客户端
    client = MySQLClient(
        host='192.168.33.10',
        port=3306,
        user='root',
        password='123456',
        database='huawei_mall'
    )

    # 测试连接
    print("\n[1] 测试数据库连接...")
    if client.test_connection():
        print("    [OK] MySQL连接成功")
    else:
        print("    [ERROR] MySQL连接失败")
        return

    # 测试用户列表
    test_users = [
        'example_user_001',  # 示例用户
        'user_002',          # 高端商务人士
        'user_003',          # 学生用户
        'user_999'           # 不存在的用户
    ]

    print("\n[2] 测试加载用户画像...")
    print("-" * 60)

    for user_id in test_users:
        print(f"\n测试用户: {user_id}")
        try:
            profile = client.load_user_profile(user_id)

            if profile:
                print(f"  [OK] 用户画像加载成功")
                print(f"    用户ID: {profile.user_id}")
                print(f"    VIP等级: {profile.vip_level}")
                print(f"    年龄段: {profile.demographics.age_group or '未设置'}")
                print(f"    所在地: {profile.demographics.location or '未设置'}")
                print(f"    性别: {profile.demographics.gender or '未设置'}")
                print(f"    偏好平台: {', '.join(profile.preferences.default_platforms)}")
                print(f"    价格区间: {profile.preferences.price_range.min} - {profile.preferences.price_range.max} 元")
                print(f"    偏好品牌: {', '.join(profile.preferences.favorite_brands) if profile.preferences.favorite_brands else '无'}")
                print(f"    兴趣标签: {', '.join(profile.interests) if profile.interests else '无'}")
            else:
                print(f"  [WARNING] 用户不存在，返回默认画像")

        except Exception as e:
            print(f"  [ERROR] 加载失败: {e}")

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

def main():
    """主函数"""
    try:
        test_user_profile()
    except Exception as e:
        print(f"\n[ERROR] 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
