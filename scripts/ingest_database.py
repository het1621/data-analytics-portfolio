import os
import csv
import sqlite3
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
SQL_DIR = os.path.join(BASE_DIR, 'sql')
DB_PATH = os.path.join(DATA_DIR, 'olist.db')
STAR_SCHEMA_DIR = os.path.join(BASE_DIR, 'dashboard', 'clean_star_schema')
os.makedirs(STAR_SCHEMA_DIR, exist_ok=True)

print(f"Initializing SQLite analytical database at: {DB_PATH}")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Performance PRAGMAs for fast bulk ingestion
cursor.execute("PRAGMA synchronous = OFF;")
cursor.execute("PRAGMA journal_mode = MEMORY;")
cursor.execute("PRAGMA cache_size = 100000;")

def parse_val(v, t):
    if v is None or v == '':
        return None
    try:
        if t == int:
            return int(float(v))
        if t == float:
            return float(v)
        return str(v).strip()
    except Exception:
        return None

def ingest_orders():
    print("Ingesting raw_orders...")
    cursor.execute("DROP TABLE IF EXISTS raw_orders;")
    cursor.execute("""
        CREATE TABLE raw_orders (
            order_id TEXT PRIMARY KEY,
            customer_id TEXT,
            order_status TEXT,
            order_purchase_timestamp TEXT,
            order_approved_at TEXT,
            order_delivered_carrier_date TEXT,
            order_delivered_customer_date TEXT,
            order_estimated_delivery_date TEXT
        );
    """)
    path = os.path.join(DATA_DIR, 'olist_orders_dataset.csv')
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        batch = [
            (
                row['order_id'], row['customer_id'], row['order_status'],
                row['order_purchase_timestamp'], parse_val(row['order_approved_at'], str),
                parse_val(row['order_delivered_carrier_date'], str),
                parse_val(row['order_delivered_customer_date'], str),
                row['order_estimated_delivery_date']
            )
            for row in reader
        ]
    cursor.executemany("INSERT INTO raw_orders VALUES (?, ?, ?, ?, ?, ?, ?, ?);", batch)
    print(f" - Loaded {len(batch):,} orders.")

def ingest_order_items():
    print("Ingesting raw_order_items...")
    cursor.execute("DROP TABLE IF EXISTS raw_order_items;")
    cursor.execute("""
        CREATE TABLE raw_order_items (
            order_id TEXT,
            order_item_id INTEGER,
            product_id TEXT,
            seller_id TEXT,
            shipping_limit_date TEXT,
            price REAL,
            freight_value REAL,
            PRIMARY KEY (order_id, order_item_id)
        );
    """)
    path = os.path.join(DATA_DIR, 'olist_order_items_dataset.csv')
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        batch = [
            (
                row['order_id'], parse_val(row['order_item_id'], int),
                row['product_id'], row['seller_id'],
                row['shipping_limit_date'],
                parse_val(row['price'], float),
                parse_val(row['freight_value'], float)
            )
            for row in reader
        ]
    cursor.executemany("INSERT INTO raw_order_items VALUES (?, ?, ?, ?, ?, ?, ?);", batch)
    print(f" - Loaded {len(batch):,} order items.")

def ingest_order_payments():
    print("Ingesting raw_order_payments...")
    cursor.execute("DROP TABLE IF EXISTS raw_order_payments;")
    cursor.execute("""
        CREATE TABLE raw_order_payments (
            order_id TEXT,
            payment_sequential INTEGER,
            payment_type TEXT,
            payment_installments INTEGER,
            payment_value REAL
        );
    """)
    path = os.path.join(DATA_DIR, 'olist_order_payments_dataset.csv')
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        batch = [
            (
                row['order_id'], parse_val(row['payment_sequential'], int),
                row['payment_type'], parse_val(row['payment_installments'], int),
                parse_val(row['payment_value'], float)
            )
            for row in reader
        ]
    cursor.executemany("INSERT INTO raw_order_payments VALUES (?, ?, ?, ?, ?);", batch)
    print(f" - Loaded {len(batch):,} payment rows.")

def ingest_order_reviews():
    print("Ingesting raw_order_reviews...")
    cursor.execute("DROP TABLE IF EXISTS raw_order_reviews;")
    cursor.execute("""
        CREATE TABLE raw_order_reviews (
            review_id TEXT,
            order_id TEXT,
            review_score INTEGER,
            review_comment_title TEXT,
            review_comment_message TEXT,
            review_creation_date TEXT,
            review_answer_timestamp TEXT
        );
    """)
    path = os.path.join(DATA_DIR, 'olist_order_reviews_dataset.csv')
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        batch = [
            (
                row['review_id'], row['order_id'],
                parse_val(row['review_score'], int),
                row.get('review_comment_title'),
                row.get('review_comment_message'),
                row['review_creation_date'],
                row['review_answer_timestamp']
            )
            for row in reader
        ]
    cursor.executemany("INSERT INTO raw_order_reviews VALUES (?, ?, ?, ?, ?, ?, ?);", batch)
    print(f" - Loaded {len(batch):,} reviews.")

def ingest_customers():
    print("Ingesting raw_customers...")
    cursor.execute("DROP TABLE IF EXISTS raw_customers;")
    cursor.execute("""
        CREATE TABLE raw_customers (
            customer_id TEXT PRIMARY KEY,
            customer_unique_id TEXT,
            customer_zip_code_prefix INTEGER,
            customer_city TEXT,
            customer_state TEXT
        );
    """)
    path = os.path.join(DATA_DIR, 'olist_customers_dataset.csv')
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        batch = [
            (
                row['customer_id'], row['customer_unique_id'],
                parse_val(row['customer_zip_code_prefix'], int),
                row['customer_city'], row['customer_state']
            )
            for row in reader
        ]
    cursor.executemany("INSERT INTO raw_customers VALUES (?, ?, ?, ?, ?);", batch)
    print(f" - Loaded {len(batch):,} customers.")

def ingest_sellers():
    print("Ingesting raw_sellers...")
    cursor.execute("DROP TABLE IF EXISTS raw_sellers;")
    cursor.execute("""
        CREATE TABLE raw_sellers (
            seller_id TEXT PRIMARY KEY,
            seller_zip_code_prefix INTEGER,
            seller_city TEXT,
            seller_state TEXT
        );
    """)
    path = os.path.join(DATA_DIR, 'olist_sellers_dataset.csv')
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        batch = [
            (
                row['seller_id'], parse_val(row['seller_zip_code_prefix'], int),
                row['seller_city'], row['seller_state']
            )
            for row in reader
        ]
    cursor.executemany("INSERT INTO raw_sellers VALUES (?, ?, ?, ?);", batch)
    print(f" - Loaded {len(batch):,} sellers.")

def ingest_products():
    print("Ingesting raw_products...")
    cursor.execute("DROP TABLE IF EXISTS raw_products;")
    cursor.execute("""
        CREATE TABLE raw_products (
            product_id TEXT PRIMARY KEY,
            product_category_name TEXT,
            product_name_lenght INTEGER,
            product_description_lenght INTEGER,
            product_photos_qty INTEGER,
            product_weight_g REAL,
            product_length_cm REAL,
            product_height_cm REAL,
            product_width_cm REAL
        );
    """)
    path = os.path.join(DATA_DIR, 'olist_products_dataset.csv')
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        batch = [
            (
                row['product_id'], parse_val(row['product_category_name'], str),
                parse_val(row['product_name_lenght'], int),
                parse_val(row['product_description_lenght'], int),
                parse_val(row['product_photos_qty'], int),
                parse_val(row['product_weight_g'], float),
                parse_val(row['product_length_cm'], float),
                parse_val(row['product_height_cm'], float),
                parse_val(row['product_width_cm'], float)
            )
            for row in reader
        ]
    cursor.executemany("INSERT INTO raw_products VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);", batch)
    print(f" - Loaded {len(batch):,} products.")

def ingest_category_translation():
    print("Ingesting raw_category_translation...")
    cursor.execute("DROP TABLE IF EXISTS raw_category_translation;")
    cursor.execute("""
        CREATE TABLE raw_category_translation (
            product_category_name TEXT PRIMARY KEY,
            product_category_name_english TEXT
        );
    """)
    path = os.path.join(DATA_DIR, 'product_category_name_translation.csv')
    with open(path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        batch = [
            (row['product_category_name'], row['product_category_name_english'])
            for row in reader
        ]
    cursor.executemany("INSERT INTO raw_category_translation VALUES (?, ?);", batch)
    print(f" - Loaded {len(batch):,} category translation pairs.")

def build_indexes():
    print("Creating performance indexes...")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_customer ON raw_orders(customer_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_items_order ON raw_order_items(order_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_items_seller ON raw_order_items(seller_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_items_product ON raw_order_items(product_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_payments_order ON raw_order_payments(order_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_reviews_order ON raw_order_reviews(order_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_cust_unique ON raw_customers(customer_unique_id);")
    conn.commit()

def execute_fact_sql():
    print("Executing 01_order_fact_table.sql to construct clean fact table...")
    sql_path = os.path.join(SQL_DIR, '01_order_fact_table.sql')
    with open(sql_path, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    # Split by semicolon and execute non-empty statements
    for stmt in sql_content.split(';'):
        stmt = stmt.strip()
        if stmt:
            cursor.execute(stmt)
    conn.commit()
    cursor.execute("SELECT COUNT(*), ROUND(SUM(merchandise_revenue), 2), SUM(is_late_delivery) FROM fact_orders;")
    count, rev, late = cursor.fetchone()
    print(f"FACT TABLE READY: {count:,} orders | Revenue: R${rev:,} | Late Deliveries: {late:,}")

def export_clean_star_schema_csvs():
    print(f"Exporting clean star schema CSVs to: {STAR_SCHEMA_DIR}...")
    
    # 1. fact_orders.csv
    cursor.execute("""
        SELECT 
            order_id, customer_id, customer_unique_id, customer_city, customer_state,
            order_status, SUBSTR(order_purchase_timestamp, 1, 10) AS order_purchase_date,
            purchase_year_month, purchase_year, total_items_count, distinct_sellers_count,
            merchandise_revenue, freight_revenue, total_order_value, total_payment_value,
            max_installments, payment_types, actual_delivery_days, estimated_delivery_days,
            days_delay_vs_estimate, is_late_delivery, review_score
        FROM fact_orders;
    """)
    headers = [d[0] for d in cursor.description]
    with open(os.path.join(STAR_SCHEMA_DIR, 'fact_orders.csv'), 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(cursor.fetchall())
    print(" - Exported fact_orders.csv")

    # 2. fact_order_items.csv
    cursor.execute("""
        SELECT 
            i.order_id, i.order_item_id, i.product_id, i.seller_id,
            SUBSTR(i.shipping_limit_date, 1, 10) AS shipping_limit_date,
            i.price, i.freight_value
        FROM raw_order_items i
        JOIN fact_orders f ON i.order_id = f.order_id;
    """)
    headers = [d[0] for d in cursor.description]
    with open(os.path.join(STAR_SCHEMA_DIR, 'fact_order_items.csv'), 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(cursor.fetchall())
    print(" - Exported fact_order_items.csv")

    # 3. dim_customers.csv
    cursor.execute("SELECT customer_id, customer_unique_id, customer_city, customer_state FROM raw_customers;")
    headers = [d[0] for d in cursor.description]
    with open(os.path.join(STAR_SCHEMA_DIR, 'dim_customers.csv'), 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(cursor.fetchall())
    print(" - Exported dim_customers.csv")

    # 4. dim_sellers.csv
    cursor.execute("SELECT seller_id, seller_city, seller_state FROM raw_sellers;")
    headers = [d[0] for d in cursor.description]
    with open(os.path.join(STAR_SCHEMA_DIR, 'dim_sellers.csv'), 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(cursor.fetchall())
    print(" - Exported dim_sellers.csv")

    # 5. dim_products.csv (translated to English)
    cursor.execute("""
        SELECT 
            p.product_id,
            COALESCE(t.product_category_name_english, p.product_category_name, 'other') AS category_name_english,
            COALESCE(p.product_category_name, 'outro') AS category_name_portuguese,
            p.product_weight_g, p.product_length_cm, p.product_height_cm, p.product_width_cm
        FROM raw_products p
        LEFT JOIN raw_category_translation t ON p.product_category_name = t.product_category_name;
    """)
    headers = [d[0] for d in cursor.description]
    with open(os.path.join(STAR_SCHEMA_DIR, 'dim_products.csv'), 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(cursor.fetchall())
    print(" - Exported dim_products.csv")

    # 6. dim_date.csv
    date_path = os.path.join(STAR_SCHEMA_DIR, 'dim_date.csv')
    with open(date_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Date', 'Year', 'Quarter', 'MonthNumber', 'MonthName', 'YearMonth', 'DayOfWeek', 'IsWeekend'])
        curr = datetime(2016, 1, 1)
        end = datetime(2018, 12, 31)
        while curr <= end:
            writer.writerow([
                curr.strftime('%Y-%m-%d'),
                curr.year,
                f"Q{(curr.month - 1) // 3 + 1}",
                curr.month,
                curr.strftime('%B'),
                curr.strftime('%Y-%m'),
                curr.strftime('%A'),
                1 if curr.weekday() >= 5 else 0
            ])
            curr += timedelta(days=1)
    print(" - Exported dim_date.csv")

if __name__ == '__main__':
    ingest_orders()
    ingest_order_items()
    ingest_order_payments()
    ingest_order_reviews()
    ingest_customers()
    ingest_sellers()
    ingest_products()
    ingest_category_translation()
    build_indexes()
    execute_fact_sql()
    export_clean_star_schema_csvs()
    conn.close()
    print("Ingestion pipeline successfully completed!")
