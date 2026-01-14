# MySQL数据库说明文档

## 数据库结构

### 数据库信息
- **数据库名**: `huawei_mall`
- **字符集**: `utf8mb4`
- **排序规则**: `utf8mb4_unicode_ci`

## 表结构

### 1. users 表（用户基本信息）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| user_id | VARCHAR(64) | 用户唯一标识 | 主键 |
| username | VARCHAR(100) | 用户名 | NOT NULL |
| vip_level | INT | VIP等级（0-5） | 默认0 |
| age_group | VARCHAR(20) | 年龄段 | - |
| location | VARCHAR(100) | 所在地区 | - |
| gender | ENUM | 性别（male/female/other） | - |
| created_at | TIMESTAMP | 创建时间 | 默认当前时间 |
| updated_at | TIMESTAMP | 更新时间 | 自动更新 |

**索引**:
- `idx_location` - 地区索引
- `idx_age_group` - 年龄段索引
- `idx_vip_level` - VIP等级索引

### 2. user_preferences 表（用户偏好设置）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | BIGINT | 自增主键 | 主键，自增 |
| user_id | VARCHAR(64) | 用户ID | 外键，关联users表 |
| preference_key | VARCHAR(50) | 偏好键 | NOT NULL |
| preference_value | TEXT | 偏好值 | - |
| created_at | TIMESTAMP | 创建时间 | 默认当前时间 |
| updated_at | TIMESTAMP | 更新时间 | 自动更新 |

**偏好键类型**:
- `default_platforms` - 默认电商平台（逗号分隔）
- `price_min` - 最低价格
- `price_max` - 最高价格
- `favorite_brands` - 偏好品牌（逗号分隔）
- `interests` - 兴趣标签（逗号分隔）

**约束**:
- 唯一键：`(user_id, preference_key)`
- 外键：`user_id` 关联到 `users.user_id`（级联删除）
- 索引：`idx_user_id`

## 测试数据

### 用户列表（10个测试用户）

| user_id | 用户名 | VIP | 年龄段 | 地区 | 性别 | 用户画像 |
|---------|--------|-----|--------|------|------|----------|
| example_user_001 | 张三 | 3 | 26-35 | 北京 | male | 年轻科技爱好者 |
| user_002 | 李四 | 5 | 36-45 | 上海 | male | 高端商务人士 |
| user_003 | 王五 | 1 | 18-25 | 广州 | female | 学生用户 |
| user_004 | 赵六 | 2 | 46-55 | 深圳 | female | 中年家庭用户 |
| user_005 | 钱七 | 4 | 26-35 | 杭州 | male | 科技发烧友 |
| user_006 | 孙八 | 0 | 55+ | 成都 | male | 老年用户 |
| user_007 | 周九 | 3 | 26-35 | 南京 | female | 女性白领 |
| user_008 | 吴十 | 4 | 18-25 | 武汉 | male | 游戏玩家 |
| user_009 | 郑十一 | 3 | 36-45 | 西安 | other | 摄影爱好者 |
| user_010 | 王十二 | 1 | 26-35 | 重庆 | female | 轻度用户 |

### 用户偏好示例

#### example_user_001（张三 - 年轻科技爱好者）
```
default_platforms: JD,TMALL,PDD
price_min: 3000
price_max: 10000
favorite_brands: 华为,小米,苹果
interests: 手机,笔记本,智能家居,游戏
```

#### user_002（李四 - 高端商务人士）
```
default_platforms: JD,TMALL
price_min: 8000
price_max: 30000
favorite_brands: 华为,苹果
interests: 手机,笔记本,手表,商务办公
```

#### user_003（王五 - 学生用户）
```
default_platforms: PDD,JD,TMALL
price_min: 500
price_max: 5000
favorite_brands: 华为,小米,OPPO
interests: 手机,耳机,平板,学习
```

## 使用说明

### 初始化数据库

```bash
# 方法1: 使用Python脚本（推荐）
python perception_module/scripts/setup_mysql.py

# 方法2: 直接执行SQL文件
mysql -h 192.168.33.10 -u root -p < perception_module/scripts/init_mysql.sql
```

### 查询示例

#### 1. 查询用户基本信息
```sql
SELECT * FROM users WHERE user_id = 'example_user_001';
```

#### 2. 查询用户偏好
```sql
SELECT
    u.username,
    p.preference_key,
    p.preference_value
FROM users u
JOIN user_preferences p ON u.user_id = p.user_id
WHERE u.user_id = 'example_user_001';
```

#### 3. 查询VIP用户
```sql
SELECT user_id, username, vip_level, location
FROM users
WHERE vip_level >= 3
ORDER BY vip_level DESC;
```

#### 4. 按年龄段统计
```sql
SELECT
    age_group,
    COUNT(*) as user_count,
    AVG(vip_level) as avg_vip
FROM users
GROUP BY age_group
ORDER BY age_group;
```

#### 5. 查询喜欢华为品牌的用户
```sql
SELECT u.user_id, u.username, p.preference_value as brands
FROM users u
JOIN user_preferences p ON u.user_id = p.user_id
WHERE p.preference_key = 'favorite_brands'
  AND p.preference_value LIKE '%华为%';
```

### 添加新用户

```sql
-- 1. 添加用户基本信息
INSERT INTO users (user_id, username, vip_level, age_group, location, gender)
VALUES ('user_new', '新用户', 2, '26-35', '北京', 'male');

-- 2. 添加用户偏好
INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('user_new', 'default_platforms', 'JD,TMALL'),
('user_new', 'price_min', '2000'),
('user_new', 'price_max', '8000'),
('user_new', 'favorite_brands', '华为'),
('user_new', 'interests', '手机,电子产品');
```

### 更新用户偏好

```sql
-- 更新价格区间
UPDATE user_preferences
SET preference_value = '5000'
WHERE user_id = 'example_user_001'
  AND preference_key = 'price_min';

-- 添加新品牌偏好
UPDATE user_preferences
SET preference_value = CONCAT(preference_value, ',OPPO')
WHERE user_id = 'example_user_001'
  AND preference_key = 'favorite_brands';
```

### 删除用户

```sql
-- 删除用户（会级联删除偏好设置）
DELETE FROM users WHERE user_id = 'user_to_delete';
```

## 数据统计

```sql
-- 综合统计
SELECT
    (SELECT COUNT(*) FROM users) as total_users,
    (SELECT COUNT(*) FROM user_preferences) as total_preferences,
    (SELECT COUNT(*) FROM users WHERE vip_level >= 3) as vip_users,
    (SELECT COUNT(DISTINCT location) FROM users) as unique_locations;
```

## 性能优化建议

### 1. 索引优化
```sql
-- 如果经常按品牌查询，可以添加全文索引
ALTER TABLE user_preferences
ADD FULLTEXT INDEX idx_preference_value (preference_value);

-- 如果经常按用户名查询
CREATE INDEX idx_username ON users(username);
```

### 2. 查询优化
- 使用 `EXPLAIN` 分析查询计划
- 避免 `SELECT *`，只查询需要的字段
- 使用 `LIMIT` 限制结果集大小

### 3. 数据维护
```sql
-- 优化表
OPTIMIZE TABLE users;
OPTIMIZE TABLE user_preferences;

-- 分析表
ANALYZE TABLE users;
ANALYZE TABLE user_preferences;
```

## Python代码示例

### 加载用户画像
```python
from perception_module.services import MySQLClient

# 初始化客户端
client = MySQLClient(
    host='192.168.33.10',
    port=3306,
    user='root',
    password='123456',
    database='huawei_mall'
)

# 加载用户画像
profile = client.load_user_profile('example_user_001')

print(f"用户ID: {profile.user_id}")
print(f"VIP等级: {profile.vip_level}")
print(f"偏好平台: {profile.preferences.default_platforms}")
print(f"价格区间: {profile.preferences.price_range.min} - {profile.preferences.price_range.max}")
print(f"偏好品牌: {profile.preferences.favorite_brands}")
print(f"兴趣标签: {profile.interests}")
print(f"年龄段: {profile.demographics.age_group}")
print(f"所在地: {profile.demographics.location}")
```

## 故障排查

### 1. 表不存在
```bash
Error: Table 'huawei_mall.users' doesn't exist
解决: python perception_module/scripts/setup_mysql.py
```

### 2. 连接失败
```bash
Error: Can't connect to MySQL server
解决: 检查MySQL服务是否运行，配置是否正确
```

### 3. 权限不足
```bash
Error: Access denied for user
解决: 检查用户名和密码，确保有足够权限
```

### 4. 外键约束错误
```bash
Error: Cannot add foreign key constraint
解决: 确保引用的表和字段存在，数据类型一致
```

## 备份与恢复

### 备份数据库
```bash
mysqldump -h 192.168.33.10 -u root -p huawei_mall > huawei_mall_backup.sql
```

### 恢复数据库
```bash
mysql -h 192.168.33.10 -u root -p huawei_mall < huawei_mall_backup.sql
```

## 扩展方向

1. **用户行为表** - 记录浏览、购买、收藏等行为
2. **用户画像更新机制** - 基于行为自动更新偏好
3. **推荐历史表** - 记录推荐结果和用户反馈
4. **用户标签表** - 更细粒度的用户标签系统
5. **用户分群** - 基于画像的用户分组管理

## 维护计划

- **每日**: 检查慢查询日志
- **每周**: 优化和分析表
- **每月**: 备份数据库
- **季度**: 清理过期数据
