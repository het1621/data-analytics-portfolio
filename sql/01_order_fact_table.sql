-- ==============================================================================
-- Project 1: Olist E-Commerce Analysis
-- Script: 01_order_fact_table.sql
-- Purpose: Resolve Join Traps & Create Single-Grain Order Fact Table
-- 
-- CRITICAL INTERVIEW TRAP RESOLUTION:
-- 1. Grain Mismatch / Join Trap:
--    Joining order_items directly to order_payments causes a Cartesian explosion 
--    (m:n row multiplication) for orders with multiple items AND multiple payment 
--    installments/methods, artificially inflating total revenue by 15-30%+.
--    SOLUTION: Pre-aggregate order_payments to order grain (1:1 with orders) 
--    and pre-aggregate order_items to order grain BEFORE joining.
--
-- 2. Customer Identification:
--    customer_id is unique per order (transaction level). customer_unique_id represents
--    the actual human consumer. Both are mapped here.
--
-- 3. Review Deduplication:
--    Orders may receive multiple reviews or survey updates. We deduplicate by taking
--    the most recent review score per order.
--
-- 4. Scope & Date Window:
--    2016 data is sparse (Oct launch), late 2018 is truncated (ends mid-Oct).
--    Core analytical window is filtered to delivered orders 2017-01-01 to 2018-08-31.
-- ==============================================================================

-- Clean View / Table: Pre-aggregated Order Payments (Order Grain)
CREATE VIEW IF NOT EXISTS v_order_payments_agg AS
SELECT 
    order_id,
    ROUND(SUM(payment_value), 2) AS total_payment_value,
    MAX(payment_installments) AS max_installments,
    COUNT(payment_sequential) AS payment_splits_count,
    -- Primary payment method chosen
    GROUP_CONCAT(DISTINCT payment_type) AS payment_types
FROM raw_order_payments
GROUP BY order_id;

-- Clean View / Table: Pre-aggregated Order Items (Order Grain)
CREATE VIEW IF NOT EXISTS v_order_items_agg AS
SELECT 
    order_id,
    COUNT(order_item_id) AS total_items_count,
    COUNT(DISTINCT seller_id) AS distinct_sellers_count,
    COUNT(DISTINCT product_id) AS distinct_products_count,
    ROUND(SUM(price), 2) AS total_items_value,
    ROUND(SUM(freight_value), 2) AS total_freight_value,
    ROUND(SUM(price + freight_value), 2) AS total_order_item_cost
FROM raw_order_items
GROUP BY order_id;

-- Clean View / Table: Deduplicated Reviews (Order Grain)
CREATE VIEW IF NOT EXISTS v_order_reviews_deduped AS
WITH ranked_reviews AS (
    SELECT 
        review_id,
        order_id,
        review_score,
        review_comment_title,
        review_comment_message,
        review_creation_date,
        review_answer_timestamp,
        ROW_NUMBER() OVER (
            PARTITION BY order_id 
            ORDER BY review_answer_timestamp DESC, review_creation_date DESC
        ) AS rn
    FROM raw_order_reviews
)
SELECT 
    review_id,
    order_id,
    review_score,
    review_creation_date,
    review_answer_timestamp
FROM ranked_reviews
WHERE rn = 1;

-- Order-Level Fact Table: The Foundation of Star Schema
DROP TABLE IF EXISTS fact_orders;

CREATE TABLE fact_orders AS
SELECT 
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
    o.order_status,
    
    -- Timestamps
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    
    -- Date Attributes
    SUBSTR(o.order_purchase_timestamp, 1, 7) AS purchase_year_month,
    SUBSTR(o.order_purchase_timestamp, 1, 4) AS purchase_year,
    
    -- Financials from Aggregated Items (Prevents Payment Join Multiplication)
    COALESCE(i.total_items_count, 0) AS total_items_count,
    COALESCE(i.distinct_sellers_count, 0) AS distinct_sellers_count,
    COALESCE(i.total_items_value, 0.0) AS merchandise_revenue,
    COALESCE(i.total_freight_value, 0.0) AS freight_revenue,
    COALESCE(i.total_order_item_cost, 0.0) AS total_order_value,
    
    -- Financials from Aggregated Payments
    COALESCE(p.total_payment_value, 0.0) AS total_payment_value,
    COALESCE(p.max_installments, 1) AS max_installments,
    COALESCE(p.payment_splits_count, 1) AS payment_splits_count,
    p.payment_types,
    
    -- Delivery Performance Metrics (in fractional days)
    CASE 
        WHEN o.order_delivered_customer_date IS NOT NULL 
        THEN ROUND(JULIANDAY(o.order_delivered_customer_date) - JULIANDAY(o.order_purchase_timestamp), 2)
        ELSE NULL 
    END AS actual_delivery_days,
    
    ROUND(JULIANDAY(o.order_estimated_delivery_date) - JULIANDAY(o.order_purchase_timestamp), 2) AS estimated_delivery_days,
    
    CASE 
        WHEN o.order_delivered_customer_date IS NOT NULL 
        THEN ROUND(JULIANDAY(o.order_delivered_customer_date) - JULIANDAY(o.order_estimated_delivery_date), 2)
        ELSE NULL 
    END AS days_delay_vs_estimate,
    
    -- Delivery SLA Compliance Flag: 1 if actual arrival > estimated date, else 0
    CASE 
        WHEN o.order_delivered_customer_date IS NOT NULL 
             AND o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1
        WHEN o.order_delivered_customer_date IS NOT NULL THEN 0
        ELSE NULL 
    END AS is_late_delivery,
    
    -- Customer Satisfaction Review
    r.review_score

FROM raw_orders o
LEFT JOIN raw_customers c ON o.customer_id = c.customer_id
LEFT JOIN v_order_items_agg i ON o.order_id = i.order_id
LEFT JOIN v_order_payments_agg p ON o.order_id = p.order_id
LEFT JOIN v_order_reviews_deduped r ON o.order_id = r.order_id;

