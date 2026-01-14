-- ============================================
-- 感知输入模块 - MySQL数据库初始化脚本
-- ============================================

-- 创建数据库
CREATE DATABASE IF NOT EXISTS huawei_mall
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE huawei_mall;

-- ============================================
-- 1. 用户基本信息表
-- ============================================
DROP TABLE IF EXISTS user_preferences;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    user_id VARCHAR(64) PRIMARY KEY COMMENT '用户唯一标识',
    username VARCHAR(100) NOT NULL COMMENT '用户名',
    vip_level INT DEFAULT 0 COMMENT 'VIP等级 (0-5)',
    age_group VARCHAR(20) COMMENT '年龄段 (18-25, 26-35, 36-45, 46-55, 55+)',
    location VARCHAR(100) COMMENT '所在地区 (省份/城市)',
    gender ENUM('male', 'female', 'other') COMMENT '性别',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_location (location),
    INDEX idx_age_group (age_group),
    INDEX idx_vip_level (vip_level)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户基本信息表';

-- ============================================
-- 2. 用户偏好设置表
-- ============================================
CREATE TABLE user_preferences (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
    user_id VARCHAR(64) NOT NULL COMMENT '用户ID',
    preference_key VARCHAR(50) NOT NULL COMMENT '偏好键 (default_platforms, price_min, price_max, favorite_brands, interests)',
    preference_value TEXT COMMENT '偏好值',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY uk_user_preference (user_id, preference_key),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户偏好设置表';

-- ============================================
-- 3. 插入测试数据
-- ============================================

-- 测试用户1: 年轻科技爱好者
INSERT INTO users (user_id, username, vip_level, age_group, location, gender) VALUES
('example_user_001', '张三', 3, '26-35', '北京', 'male');

INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('example_user_001', 'default_platforms', 'JD,TMALL,PDD'),
('example_user_001', 'price_min', '3000'),
('example_user_001', 'price_max', '10000'),
('example_user_001', 'favorite_brands', '华为,小米,苹果'),
('example_user_001', 'interests', '手机,笔记本,智能家居,游戏');

-- 测试用户2: 高端商务人士
INSERT INTO users (user_id, username, vip_level, age_group, location, gender) VALUES
('user_002', '李四', 5, '36-45', '上海', 'male');

INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('user_002', 'default_platforms', 'JD,TMALL'),
('user_002', 'price_min', '8000'),
('user_002', 'price_max', '30000'),
('user_002', 'favorite_brands', '华为,苹果'),
('user_002', 'interests', '手机,笔记本,手表,商务办公');

-- 测试用户3: 学生用户
INSERT INTO users (user_id, username, vip_level, age_group, location, gender) VALUES
('user_003', '王五', 1, '18-25', '广州', 'female');

INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('user_003', 'default_platforms', 'PDD,JD,TMALL'),
('user_003', 'price_min', '500'),
('user_003', 'price_max', '5000'),
('user_003', 'favorite_brands', '华为,小米,OPPO'),
('user_003', 'interests', '手机,耳机,平板,学习');

-- 测试用户4: 中年家庭用户
INSERT INTO users (user_id, username, vip_level, age_group, location, gender) VALUES
('user_004', '赵六', 2, '46-55', '深圳', 'female');

INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('user_004', 'default_platforms', 'JD,TMALL,PDD'),
('user_004', 'price_min', '2000'),
('user_004', 'price_max', '8000'),
('user_004', 'favorite_brands', '华为'),
('user_004', 'interests', '手机,路由器,智慧屏,家电');

-- 测试用户5: 科技发烧友
INSERT INTO users (user_id, username, vip_level, age_group, location, gender) VALUES
('user_005', '钱七', 4, '26-35', '杭州', 'male');

INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('user_005', 'default_platforms', 'JD,TMALL'),
('user_005', 'price_min', '5000'),
('user_005', 'price_max', '20000'),
('user_005', 'favorite_brands', '华为,苹果,索尼'),
('user_005', 'interests', '手机,笔记本,手表,耳机,音箱,智能家居');

-- 测试用户6: 老年用户
INSERT INTO users (user_id, username, vip_level, age_group, location, gender) VALUES
('user_006', '孙八', 0, '55+', '成都', 'male');

INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('user_006', 'default_platforms', 'JD,TMALL'),
('user_006', 'price_min', '1000'),
('user_006', 'price_max', '4000'),
('user_006', 'favorite_brands', '华为'),
('user_006', 'interests', '手机,手表,健康');

-- 测试用户7: 女性白领
INSERT INTO users (user_id, username, vip_level, age_group, location, gender) VALUES
('user_007', '周九', 3, '26-35', '南京', 'female');

INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('user_007', 'default_platforms', 'TMALL,JD'),
('user_007', 'price_min', '3000'),
('user_007', 'price_max', '12000'),
('user_007', 'favorite_brands', '华为,苹果,OPPO'),
('user_007', 'interests', '手机,手表,耳机,时尚,摄影');

-- 测试用户8: 游戏玩家
INSERT INTO users (user_id, username, vip_level, age_group, location, gender) VALUES
('user_008', '吴十', 4, '18-25', '武汉', 'male');

INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('user_008', 'default_platforms', 'JD,TMALL,PDD'),
('user_008', 'price_min', '6000'),
('user_008', 'price_max', '15000'),
('user_008', 'favorite_brands', '华为,小米,ROG'),
('user_008', 'interests', '手机,笔记本,游戏,电竞');

-- 测试用户9: 摄影爱好者
INSERT INTO users (user_id, username, vip_level, age_group, location, gender) VALUES
('user_009', '郑十一', 3, '36-45', '西安', 'other');

INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('user_009', 'default_platforms', 'JD,TMALL'),
('user_009', 'price_min', '5000'),
('user_009', 'price_max', '18000'),
('user_009', 'favorite_brands', '华为,苹果,索尼'),
('user_009', 'interests', '手机,平板,摄影,视频');

-- 测试用户10: 轻度用户
INSERT INTO users (user_id, username, vip_level, age_group, location, gender) VALUES
('user_010', '王十二', 1, '26-35', '重庆', 'female');

INSERT INTO user_preferences (user_id, preference_key, preference_value) VALUES
('user_010', 'default_platforms', 'PDD,JD,TMALL'),
('user_010', 'price_min', '1000'),
('user_010', 'price_max', '6000'),
('user_010', 'favorite_brands', '华为,小米'),
('user_010', 'interests', '手机,耳机');

-- ============================================
-- 4. 数据验证查询
-- ============================================

-- 查看所有用户
SELECT
    u.user_id,
    u.username,
    u.vip_level,
    u.age_group,
    u.location,
    u.gender,
    COUNT(p.id) as preference_count
FROM users u
LEFT JOIN user_preferences p ON u.user_id = p.user_id
GROUP BY u.user_id
ORDER BY u.user_id;

-- 查看用户偏好设置示例
SELECT
    u.username,
    p.preference_key,
    p.preference_value
FROM users u
JOIN user_preferences p ON u.user_id = p.user_id
WHERE u.user_id = 'example_user_001'
ORDER BY p.preference_key;

-- 统计信息
SELECT
    '总用户数' as metric,
    COUNT(*) as value
FROM users
UNION ALL
SELECT
    '总偏好设置数' as metric,
    COUNT(*) as value
FROM user_preferences
UNION ALL
SELECT
    'VIP用户数' as metric,
    COUNT(*) as value
FROM users
WHERE vip_level >= 3;

-- ============================================
-- 完成提示
-- ============================================
SELECT '数据库初始化完成！' as status, NOW() as timestamp;
