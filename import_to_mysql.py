import pandas as pd
import mysql.connector
from mysql.connector import Error

# Database configuration
DB_CONFIG = {
    'host': '192.168.33.10',
    'port': 3306,
    'user': 'root',
    'password': '123456',
    'database': 'huawei_mall'
}

def create_database():
    """Create database"""
    try:
        connection = mysql.connector.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
        cursor = connection.cursor()

        # Drop database if exists
        cursor.execute("DROP DATABASE IF EXISTS huawei_mall")
        print("Dropped existing database (if any)")

        # Create database
        cursor.execute("CREATE DATABASE huawei_mall CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print("Database 'huawei_mall' created successfully")

        cursor.close()
        connection.close()

    except Error as e:
        print(f"Error creating database: {e}")
        raise

def create_tables():
    """Create tables"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        cursor = connection.cursor()

        # Products table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INT PRIMARY KEY,
            product_name VARCHAR(255) NOT NULL,
            category VARCHAR(50) NOT NULL,
            brand VARCHAR(50),
            price DECIMAL(10, 2),
            stock INT,
            sales_count INT,
            rating DECIMAL(2, 1),
            created_at DATETIME,
            updated_at DATETIME,
            INDEX idx_category (category),
            INDEX idx_brand (brand)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        print("Table 'products' created")

        # Reviews table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            review_id INT PRIMARY KEY,
            product_id INT NOT NULL,
            user_id INT,
            user_name VARCHAR(100),
            rating INT,
            content TEXT,
            images TEXT,
            helpful_count INT DEFAULT 0,
            created_at DATETIME,
            INDEX idx_product_id (product_id),
            FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        print("Table 'reviews' created")

        # QA table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS qa (
            qa_id INT PRIMARY KEY,
            product_id INT NOT NULL,
            question_user_id INT,
            question_user_name VARCHAR(100),
            question TEXT,
            question_time DATETIME,
            answer_user_id INT,
            answer_user_name VARCHAR(100),
            answer TEXT,
            answer_time DATETIME,
            helpful_count INT DEFAULT 0,
            INDEX idx_product_id (product_id),
            FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        print("Table 'qa' created")

        # Product details table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS product_details (
            detail_id INT PRIMARY KEY,
            product_id INT NOT NULL UNIQUE,
            description TEXT,
            specifications TEXT,
            images TEXT,
            video_url VARCHAR(500),
            warranty TEXT,
            FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        print("Table 'product_details' created")

        connection.commit()
        cursor.close()
        connection.close()
        print("\nAll tables created successfully!")

    except Error as e:
        print(f"Error creating tables: {e}")
        raise

def import_data():
    """Import data from Excel"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        cursor = connection.cursor()

        # Read Excel file
        print("\nReading Excel file...")
        excel_file = pd.ExcelFile('data.xlsx')

        # Import products
        print("Importing products...")
        products_df = pd.read_excel(excel_file, sheet_name='商品表')
        for _, row in products_df.iterrows():
            cursor.execute("""
                INSERT INTO products (product_id, product_name, category, brand, price,
                                     stock, sales_count, rating, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                int(row['product_id']),
                str(row['product_name']),
                str(row['category']),
                str(row['brand']),
                float(row['price']),
                int(row['stock']),
                int(row['sales_count']),
                float(row['rating']),
                str(row['created_at']),
                str(row['updated_at'])
            ))
        connection.commit()
        print(f"  Imported {len(products_df)} products")

        # Import reviews
        print("Importing reviews...")
        reviews_df = pd.read_excel(excel_file, sheet_name='用户评论表')
        for _, row in reviews_df.iterrows():
            cursor.execute("""
                INSERT INTO reviews (review_id, product_id, user_id, user_name, rating,
                                    content, images, helpful_count, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                int(row['review_id']),
                int(row['product_id']),
                int(row['user_id']),
                str(row['user_name']),
                int(row['rating']),
                str(row['content']),
                str(row['images']) if pd.notna(row['images']) else '',
                int(row['helpful_count']),
                str(row['created_at'])
            ))
        connection.commit()
        print(f"  Imported {len(reviews_df)} reviews")

        # Import QA
        print("Importing QA data...")
        qa_df = pd.read_excel(excel_file, sheet_name='QA问答表')
        for _, row in qa_df.iterrows():
            cursor.execute("""
                INSERT INTO qa (qa_id, product_id, question_user_id, question_user_name,
                               question, question_time, answer_user_id, answer_user_name,
                               answer, answer_time, helpful_count)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                int(row['qa_id']),
                int(row['product_id']),
                int(row['question_user_id']),
                str(row['question_user_name']),
                str(row['question']),
                str(row['question_time']),
                int(row['answer_user_id']),
                str(row['answer_user_name']),
                str(row['answer']),
                str(row['answer_time']),
                int(row['helpful_count'])
            ))
        connection.commit()
        print(f"  Imported {len(qa_df)} QA records")

        # Import product details
        print("Importing product details...")
        details_df = pd.read_excel(excel_file, sheet_name='商品详情表')
        for _, row in details_df.iterrows():
            cursor.execute("""
                INSERT INTO product_details (detail_id, product_id, description,
                                            specifications, images, video_url, warranty)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                int(row['detail_id']),
                int(row['product_id']),
                str(row['description']),
                str(row['specifications']),
                str(row['images']),
                str(row['video_url']) if pd.notna(row['video_url']) else '',
                str(row['warranty'])
            ))
        connection.commit()
        print(f"  Imported {len(details_df)} product details")

        cursor.close()
        connection.close()
        print("\nAll data imported successfully!")

    except Error as e:
        print(f"Error importing data: {e}")
        raise

if __name__ == '__main__':
    print("Step 1: Creating database...")
    create_database()

    print("\nStep 2: Creating tables...")
    create_tables()

    print("\nStep 3: Importing data...")
    import_data()

    print("\n" + "="*50)
    print("Database setup completed successfully!")
    print("="*50)
