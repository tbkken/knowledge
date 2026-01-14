"""
MySQL数据库初始化脚本
执行SQL文件创建表和测试数据
"""
import os
import sys
import pymysql
from pathlib import Path

# MySQL配置（从config.yaml读取）
MYSQL_CONFIG = {
    'host': '192.168.33.10',
    'port': 3306,
    'user': 'root',
    'password': '123456',
    'charset': 'utf8mb4'
}

def execute_sql_file(sql_file_path: str):
    """执行SQL文件"""
    print("=" * 60)
    print("MySQL数据库初始化")
    print("=" * 60)
    print(f"\n连接信息:")
    print(f"  主机: {MYSQL_CONFIG['host']}:{MYSQL_CONFIG['port']}")
    print(f"  用户: {MYSQL_CONFIG['user']}")
    print(f"  SQL文件: {sql_file_path}")

    # 读取SQL文件
    if not os.path.exists(sql_file_path):
        print(f"\n[ERROR] SQL文件不存在: {sql_file_path}")
        return False

    with open(sql_file_path, 'r', encoding='utf-8') as f:
        sql_content = f.read()

    print(f"\n[OK] SQL文件读取成功，共 {len(sql_content)} 字符")

    try:
        # 连接MySQL
        print("\n正在连接MySQL...")
        conn = pymysql.connect(**MYSQL_CONFIG)
        print("[OK] MySQL连接成功")

        cursor = conn.cursor()

        # 分割SQL语句（按分号分割，但排除注释中的分号）
        statements = []
        current_statement = []
        in_comment = False

        for line in sql_content.split('\n'):
            stripped = line.strip()

            # 跳过空行和单行注释
            if not stripped or stripped.startswith('--'):
                continue

            current_statement.append(line)

            # 如果行以分号结尾，则是一个完整的语句
            if stripped.endswith(';'):
                statements.append('\n'.join(current_statement))
                current_statement = []

        # 执行SQL语句
        print(f"\n开始执行SQL语句（共 {len(statements)} 条）...")
        print("-" * 60)

        executed = 0
        errors = 0

        for i, statement in enumerate(statements, 1):
            statement = statement.strip()
            if not statement:
                continue

            try:
                # 显示正在执行的语句（简短形式）
                stmt_preview = statement[:100].replace('\n', ' ').strip()
                if len(statement) > 100:
                    stmt_preview += "..."

                cursor.execute(statement)

                # 如果是SELECT语句，显示结果
                if statement.upper().startswith('SELECT'):
                    results = cursor.fetchall()
                    if results:
                        print(f"\n[{i}] 查询结果:")
                        for row in results:
                            print(f"    {row}")
                else:
                    print(f"[{i}] 执行成功: {stmt_preview}")

                executed += 1

            except Exception as e:
                # 某些错误可以忽略（如表已存在等）
                error_msg = str(e).lower()
                if 'already exists' in error_msg or 'duplicate' in error_msg:
                    print(f"[{i}] 警告（忽略）: {e}")
                else:
                    print(f"[{i}] [ERROR] {e}")
                    print(f"    语句: {stmt_preview}")
                    errors += 1

        conn.commit()

        print("\n" + "-" * 60)
        print(f"\n执行统计:")
        print(f"  成功: {executed} 条")
        print(f"  错误: {errors} 条")

        if errors == 0:
            print(f"\n[OK] 数据库初始化完成！")
        else:
            print(f"\n[WARNING] 数据库初始化完成，但有 {errors} 个错误")

        cursor.close()
        conn.close()

        return True

    except Exception as e:
        print(f"\n[ERROR] 数据库初始化失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def verify_database():
    """验证数据库和表是否创建成功"""
    print("\n" + "=" * 60)
    print("验证数据库")
    print("=" * 60)

    try:
        # 连接到huawei_mall数据库
        config = MYSQL_CONFIG.copy()
        config['database'] = 'huawei_mall'

        conn = pymysql.connect(**config)
        cursor = conn.cursor()

        # 检查表
        print("\n检查表结构:")
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        print(f"  数据库中的表: {[t[0] for t in tables]}")

        # 统计用户数
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        print(f"\n用户数据统计:")
        print(f"  用户总数: {user_count}")

        # 统计偏好设置数
        cursor.execute("SELECT COUNT(*) FROM user_preferences")
        pref_count = cursor.fetchone()[0]
        print(f"  偏好设置总数: {pref_count}")

        # 显示示例用户
        print(f"\n示例用户:")
        cursor.execute("""
            SELECT user_id, username, vip_level, age_group, location, gender
            FROM users
            LIMIT 3
        """)
        for row in cursor.fetchall():
            print(f"  - {row[0]}: {row[1]} (VIP{row[2]}, {row[3]}, {row[4]})")

        cursor.close()
        conn.close()

        print("\n[OK] 数据库验证成功！")
        return True

    except Exception as e:
        print(f"\n[ERROR] 数据库验证失败: {e}")
        return False

def main():
    """主函数"""
    # 获取SQL文件路径
    script_dir = Path(__file__).parent
    sql_file = script_dir / "init_mysql.sql"

    # 执行SQL文件
    success = execute_sql_file(str(sql_file))

    if success:
        # 验证数据库
        verify_database()

        print("\n" + "=" * 60)
        print("下一步:")
        print("=" * 60)
        print("1. 运行测试: python -m perception_module.example")
        print("2. 查看数据: mysql -h 192.168.33.10 -u root -p huawei_mall")
        print("3. 启动服务: python perception_module/run.py")
    else:
        print("\n" + "=" * 60)
        print("初始化失败，请检查:")
        print("=" * 60)
        print("1. MySQL服务是否运行")
        print("2. 连接信息是否正确")
        print("3. 用户是否有足够权限")
        sys.exit(1)

if __name__ == "__main__":
    main()
