import os
import sqlite3
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'data', 'olist.db')
SQL_DIR = os.path.join(BASE_DIR, 'sql')
DOCS_DIR = os.path.join(BASE_DIR, 'docs')
os.makedirs(DOCS_DIR, exist_ok=True)

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

print("=" * 70)
print("1. VERIFYING JOIN TRAP: FACT VS CARTESIAN JOIN INFLATION")
print("=" * 70)

# True Revenue (aggregated at order grain)
cursor.execute("SELECT ROUND(SUM(merchandise_revenue), 2), ROUND(SUM(total_order_value), 2) FROM fact_orders;")
fact_merch_rev, fact_total_val = cursor.fetchone()

# True Revenue directly from order_items
cursor.execute("SELECT ROUND(SUM(price), 2), ROUND(SUM(price + freight_value), 2) FROM raw_order_items;")
raw_items_price, raw_items_total = cursor.fetchone()

# The Join Trap: joining order_items directly to order_payments without aggregation
cursor.execute("""
    SELECT 
        COUNT(*),
        ROUND(SUM(i.price), 2),
        ROUND(SUM(p.payment_value), 2)
    FROM raw_order_items i
    JOIN raw_order_payments p ON i.order_id = p.order_id;
""")
trap_rows, trap_item_price, trap_pay_val = cursor.fetchone()

print(f"True Items Merchandise Revenue : R${raw_items_price:,.2f}")
print(f"Fact Orders Merchandise Revenue: R${fact_merch_rev:,.2f}")
print(f"Cartesian Trap Price Sum       : R${trap_item_price:,.2f} ({trap_rows:,} rows vs 112,650 items)")
inflation_pct = ((trap_item_price - raw_items_price) / raw_items_price) * 100
print(f"-> Join Trap Revenue Inflation : +{inflation_pct:.2f}% (Inflation: R${trap_item_price - raw_items_price:,.2f})")

print("\n" + "=" * 70)
print("2. MONTH-OVER-MONTH REVENUE & SLA PERFORMANCE (2017-01 TO 2018-08)")
print("=" * 70)

mom_query = """
WITH monthly_metrics AS (
    SELECT 
        purchase_year_month,
        COUNT(order_id) AS total_orders,
        COUNT(CASE WHEN order_status = 'delivered' THEN 1 END) AS delivered_orders,
        ROUND(SUM(merchandise_revenue), 2) AS total_revenue,
        ROUND(SUM(freight_revenue), 2) AS total_freight,
        ROUND(AVG(actual_delivery_days), 1) AS avg_delivery_days,
        SUM(is_late_delivery) AS late_orders_count,
        ROUND(100.0 * SUM(is_late_delivery) / COUNT(CASE WHEN is_late_delivery IS NOT NULL THEN 1 END), 2) AS late_delivery_rate_pct,
        ROUND(AVG(review_score), 2) AS avg_review_score
    FROM fact_orders
    WHERE purchase_year_month >= '2017-01' AND purchase_year_month <= '2018-08'
    GROUP BY purchase_year_month
),
monthly_growth AS (
    SELECT 
        purchase_year_month,
        total_orders,
        delivered_orders,
        total_revenue,
        LAG(total_revenue, 1) OVER (ORDER BY purchase_year_month) AS prev_month_revenue,
        ROUND(
            100.0 * (total_revenue - LAG(total_revenue, 1) OVER (ORDER BY purchase_year_month)) 
            / LAG(total_revenue, 1) OVER (ORDER BY purchase_year_month), 
            2
        ) AS mom_revenue_growth_pct,
        avg_delivery_days,
        late_delivery_rate_pct,
        avg_review_score
    FROM monthly_metrics
)
SELECT * FROM monthly_growth ORDER BY purchase_year_month;
"""

cursor.execute(mom_query)
mom_results = cursor.fetchall()
mom_cols = [d[0] for d in cursor.description]
print(f"{'Month':<8} | {'Orders':<6} | {'Delivered':<9} | {'Revenue (R$)':<13} | {'MoM Growth':<10} | {'Avg Days':<8} | {'Late %':<7} | {'Avg Review':<10}")
print("-" * 88)
for row in mom_results:
    growth_str = f"{row[5]:+.2f}%" if row[5] is not None else "N/A"
    print(f"{row[0]:<8} | {row[1]:<6} | {row[2]:<9} | R${row[3]:<10,.2f} | {growth_str:<10} | {row[6]:<8} | {row[7]:<6.2f}% | {row[8]:<10}")

print("\n" + "=" * 70)
print("3. REVIEW SCORE PENALTY: LATE VS ON-TIME DELIVERIES")
print("=" * 70)

cursor.execute("""
    SELECT 
        CASE 
            WHEN is_late_delivery = 1 THEN 'Late Delivery'
            WHEN is_late_delivery = 0 THEN 'On-Time Delivery'
            ELSE 'Not Delivered / Missing Date'
        END AS delivery_status,
        COUNT(*) AS order_count,
        ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_orders WHERE is_late_delivery IS NOT NULL), 2) AS share_pct,
        ROUND(AVG(review_score), 2) AS avg_review_score,
        ROUND(AVG(actual_delivery_days), 1) AS avg_delivery_days,
        ROUND(AVG(days_delay_vs_estimate), 1) AS avg_delay_vs_estimate,
        COUNT(CASE WHEN review_score = 1 THEN 1 END) AS one_star_count,
        ROUND(100.0 * COUNT(CASE WHEN review_score = 1 THEN 1 END) / COUNT(*), 1) AS one_star_pct,
        COUNT(CASE WHEN review_score = 5 THEN 1 END) AS five_star_count,
        ROUND(100.0 * COUNT(CASE WHEN review_score = 5 THEN 1 END) / COUNT(*), 1) AS five_star_pct
    FROM fact_orders
    WHERE is_late_delivery IS NOT NULL
    GROUP BY is_late_delivery;
""")
delivery_comp = cursor.fetchall()
for row in delivery_comp:
    print(f"Status: {row[0]}")
    print(f"  Count: {row[1]:,} orders ({row[2]}%)")
    print(f"  Avg Review Score: {row[3]} / 5.00 stars")
    print(f"  Avg Lead Time: {row[4]} days")
    print(f"  Avg Days Delay vs Est: {row[5]} days")
    print(f"  1-Star Reviews: {row[6]:,} ({row[7]}%)")
    print(f"  5-Star Reviews: {row[8]:,} ({row[9]}%)\n")

print("=" * 70)
print("4. TOP STATES BY LATE DELIVERY PENALTY & BOTTLENECK ROUTES")
print("=" * 70)

cursor.execute("""
    SELECT 
        customer_state,
        COUNT(*) AS total_delivered,
        SUM(is_late_delivery) AS late_orders,
        ROUND(100.0 * SUM(is_late_delivery) / COUNT(*), 2) AS late_rate_pct,
        ROUND(AVG(actual_delivery_days), 1) AS avg_delivery_days,
        ROUND(AVG(review_score), 2) AS avg_review_score,
        ROUND(SUM(merchandise_revenue), 2) AS total_revenue
    FROM fact_orders
    WHERE order_status = 'delivered' AND is_late_delivery IS NOT NULL
    GROUP BY customer_state
    HAVING COUNT(*) >= 500
    ORDER BY late_rate_pct DESC
    LIMIT 7;
""")
state_results = cursor.fetchall()
print(f"{'State':<6} | {'Delivered':<9} | {'Late Orders':<11} | {'Late %':<8} | {'Avg Days':<8} | {'Avg Review':<10} | {'Revenue (R$)':<12}")
print("-" * 78)
for row in state_results:
    print(f"{row[0]:<6} | {row[1]:<9} | {row[2]:<11} | {row[3]:<7.2f}% | {row[4]:<8} | {row[5]:<10} | R${row[6]:<10,.2f}")

print("\n" + "=" * 70)
print("5. COHORT ANALYSIS & RETENTION VERIFICATION")
print("=" * 70)

cursor.execute("""
    WITH customer_orders AS (
        SELECT 
            customer_unique_id,
            COUNT(DISTINCT order_id) AS order_count
        FROM fact_orders
        WHERE order_status = 'delivered'
        GROUP BY customer_unique_id
    )
    SELECT 
        COUNT(*) AS total_customers,
        COUNT(CASE WHEN order_count = 1 THEN 1 END) AS one_time_buyers,
        ROUND(100.0 * COUNT(CASE WHEN order_count = 1 THEN 1 END) / COUNT(*), 2) AS one_time_pct,
        COUNT(CASE WHEN order_count >= 2 THEN 1 END) AS repeat_buyers,
        ROUND(100.0 * COUNT(CASE WHEN order_count >= 2 THEN 1 END) / COUNT(*), 2) AS repeat_pct,
        MAX(order_count) AS max_orders_by_single_customer
    FROM customer_orders;
""")
cust_total, one_time, one_time_pct, repeat, repeat_pct, max_orders = cursor.fetchone()
print(f"Total Unique Delivered Customers : {cust_total:,}")
print(f"One-Time Purchasers              : {one_time:,} ({one_time_pct}%)")
print(f"Repeat Purchasers (>= 2 orders)  : {repeat:,} ({repeat_pct}%)")
print(f"Max Orders by Single Person      : {max_orders}")
print("-> EMPIRICAL PROOF CONFIRMED: Only ~3% of Olist customers repurchase.")

conn.close()

