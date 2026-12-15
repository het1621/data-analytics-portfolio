-- ==============================================================================
-- Project 1: Olist E-Commerce Analysis
-- Script: 03_cohort_analysis.sql
-- Purpose: Customer Cohort Retention Analysis (Monthly Cohorts)
--
-- CRITICAL DATA INSIGHT:
-- customer_id is a unique transaction token per order. customer_unique_id identifies
-- the actual person. Only ~3% of Olist customers make a repeat purchase.
-- This query computes cohort retention month-over-month to empirically quantify
-- repeat behavior, demonstrating why e-commerce retention must be caveated and why
-- the primary business lever for Olist is first-time delivery experience & NPS.
-- ==============================================================================

WITH customer_first_purchase AS (
    SELECT 
        customer_unique_id,
        MIN(purchase_year_month) AS cohort_month
    FROM fact_orders
    WHERE order_status = 'delivered'
      AND purchase_year_month >= '2017-01' AND purchase_year_month <= '2018-08'
    GROUP BY customer_unique_id
),
customer_orders AS (
    SELECT 
        f.customer_unique_id,
        c.cohort_month,
        f.purchase_year_month AS order_month,
        -- Calculate month offset (period index)
        (CAST(SUBSTR(f.purchase_year_month, 1, 4) AS INT) - CAST(SUBSTR(c.cohort_month, 1, 4) AS INT)) * 12 +
        (CAST(SUBSTR(f.purchase_year_month, 6, 2) AS INT) - CAST(SUBSTR(c.cohort_month, 6, 2) AS INT)) AS month_number,
        f.merchandise_revenue
    FROM fact_orders f
    JOIN customer_first_purchase c ON f.customer_unique_id = c.customer_unique_id
    WHERE f.order_status = 'delivered'
      AND f.purchase_year_month >= '2017-01' AND f.purchase_year_month <= '2018-08'
),
cohort_sizes AS (
    SELECT 
        cohort_month,
        COUNT(DISTINCT customer_unique_id) AS cohort_size
    FROM customer_first_purchase
    GROUP BY cohort_month
),
cohort_retention AS (
    SELECT 
        co.cohort_month,
        cs.cohort_size,
        co.month_number,
        COUNT(DISTINCT co.customer_unique_id) AS active_customers,
        ROUND(100.0 * COUNT(DISTINCT co.customer_unique_id) / cs.cohort_size, 2) AS retention_rate_pct,
        ROUND(SUM(co.merchandise_revenue), 2) AS cohort_period_revenue
    FROM customer_orders co
    JOIN cohort_sizes cs ON co.cohort_month = cs.cohort_month
    GROUP BY co.cohort_month, cs.cohort_size, co.month_number
)
SELECT 
    cohort_month,
    cohort_size,
    month_number,
    active_customers,
    retention_rate_pct,
    cohort_period_revenue
FROM cohort_retention
ORDER BY cohort_month, month_number;

