-- ==============================================================================
-- Project 1: Olist E-Commerce Analysis
-- Script: 02_advanced_queries.sql
-- Purpose: Advanced Window Functions (LAG, RANK, NTILE) & CTE Analysis
-- ==============================================================================

-- ------------------------------------------------------------------------------
-- QUERY 1: Month-over-Month (MoM) Revenue Growth & Delivery Health using LAG()
-- ------------------------------------------------------------------------------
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


-- ------------------------------------------------------------------------------
-- QUERY 2: Top Sellers and Product Categories per State using RANK()
-- ------------------------------------------------------------------------------
-- 2A. Top 3 Revenue-Generating Sellers Per Seller State
WITH seller_state_performance AS (
    SELECT 
        s.seller_state,
        s.seller_id,
        s.seller_city,
        COUNT(DISTINCT i.order_id) AS total_orders_fulfilled,
        ROUND(SUM(i.price), 2) AS total_seller_revenue,
        ROUND(AVG(f.is_late_delivery) * 100, 1) AS seller_late_rate_pct,
        ROUND(AVG(f.review_score), 2) AS seller_avg_review_score,
        DENSE_RANK() OVER (
            PARTITION BY s.seller_state 
            ORDER BY SUM(i.price) DESC
        ) AS state_seller_rank
    FROM raw_order_items i
    JOIN raw_sellers s ON i.seller_id = s.seller_id
    JOIN fact_orders f ON i.order_id = f.order_id
    WHERE f.order_status = 'delivered'
      AND f.purchase_year_month >= '2017-01' AND f.purchase_year_month <= '2018-08'
    GROUP BY s.seller_state, s.seller_id, s.seller_city
)
SELECT *
FROM seller_state_performance
WHERE state_seller_rank <= 3
ORDER BY seller_state, state_seller_rank;


-- 2B. Top 3 Product Categories per Customer State by Total GMV
WITH category_translations AS (
    SELECT 
        p.product_id,
        COALESCE(t.product_category_name_english, p.product_category_name, 'unlabeled') AS category_name
    FROM raw_products p
    LEFT JOIN raw_category_translation t ON p.product_category_name = t.product_category_name
),
state_category_revenue AS (
    SELECT 
        f.customer_state,
        ct.category_name,
        COUNT(DISTINCT f.order_id) AS total_orders,
        ROUND(SUM(i.price), 2) AS category_gmv,
        DENSE_RANK() OVER (
            PARTITION BY f.customer_state 
            ORDER BY SUM(i.price) DESC
        ) AS category_state_rank
    FROM fact_orders f
    JOIN raw_order_items i ON f.order_id = i.order_id
    JOIN category_translations ct ON i.product_id = ct.product_id
    WHERE f.order_status = 'delivered'
      AND f.purchase_year_month >= '2017-01' AND f.purchase_year_month <= '2018-08'
    GROUP BY f.customer_state, ct.category_name
)
SELECT *
FROM state_category_revenue
WHERE category_state_rank <= 3
ORDER BY customer_state, category_state_rank;


-- ------------------------------------------------------------------------------
-- QUERY 3: Customer RFM Segmentation using NTILE(5)
-- ------------------------------------------------------------------------------
-- Note: Reference max date set to 2018-09-03 for consistent recency scoring
WITH customer_aggregates AS (
    SELECT 
        customer_unique_id,
        COUNT(DISTINCT order_id) AS total_orders,
        ROUND(SUM(merchandise_revenue), 2) AS total_monetary_value,
        ROUND(JULIANDAY('2018-09-03') - JULIANDAY(MAX(order_purchase_timestamp)), 1) AS recency_days,
        ROUND(AVG(review_score), 2) AS avg_review_score,
        ROUND(AVG(is_late_delivery) * 100, 1) AS late_order_pct
    FROM fact_orders
    WHERE order_status = 'delivered'
      AND purchase_year_month >= '2017-01' AND purchase_year_month <= '2018-08'
    GROUP BY customer_unique_id
),
rfm_scores AS (
    SELECT 
        customer_unique_id,
        total_orders,
        total_monetary_value,
        recency_days,
        avg_review_score,
        late_order_pct,
        -- Higher Recency score = More recent (fewer days ago)
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        -- Frequency score: most customers order once (~97%), NTILE breaks ties
        NTILE(5) OVER (ORDER BY total_orders ASC) AS f_score,
        -- Monetary score: higher spend gets higher score
        NTILE(5) OVER (ORDER BY total_monetary_value ASC) AS m_score
    FROM customer_aggregates
),
rfm_classified AS (
    SELECT 
        customer_unique_id,
        total_orders,
        total_monetary_value,
        recency_days,
        r_score,
        f_score,
        m_score,
        (r_score + f_score + m_score) AS composite_rfm_score,
        CASE 
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND m_score >= 4 THEN 'High-Value Loyal'
            WHEN r_score >= 4 AND f_score = 1 THEN 'New Customers'
            WHEN r_score <= 2 AND m_score >= 4 THEN 'At Risk / High Value'
            WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating / Lost'
            ELSE 'Mid-Tier / Potential'
        END AS customer_segment
    FROM rfm_scores
)
SELECT 
    customer_segment,
    COUNT(*) AS total_customers,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(total_orders), 2) AS avg_frequency,
    ROUND(AVG(total_monetary_value), 2) AS avg_monetary_spend,
    ROUND(SUM(total_monetary_value), 2) AS total_segment_revenue
FROM rfm_classified
GROUP BY customer_segment
ORDER BY total_segment_revenue DESC;

