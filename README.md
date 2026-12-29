# Het Patel — Data Analytics Portfolio (SQL, Power BI, Excel, Python)

> **4 End-to-End Business & Data Analytics Projects** | [Resume (PDF)](./resume/Het_Patel_Resume.pdf) | [GitHub Profile](https://github.com/het1621)

| # | Project | Core Stack | Key Finding / Outcome | Documentation |
|---|---|---|---|---|
| **1** | **Olist E-Commerce Logistics & Revenue Analysis** | SQL (SQLite), Power BI (DAX/M), Excel, Python | Fixed a **+4.54% (R$617k)** payment join trap across 99k+ orders; proved late deliveries cut review scores by **1.72 stars** (4.29 to 2.57) with an Excel SQL baseline & join-trap audit workbook. | [Project 1 Docs](./docs/README.md) &bull; [DAX & M Guide](./dashboard/dax_and_power_query.md) |
| **2** | **India Road Safety & Fatality Severity (MoRTH 2018–2022)** | Python, Pandas, Advanced Excel (`XLOOKUP`, `LET`), Power Query | Normalized 36 states/UTs; uncovered an **8x lethality gap** (Kerala 9.8% vs. Bihar 82.4%) and modeled a **₹1,000 Cr** intervention saving **4,112 lives/year**. | [Project 2 Docs](./project2_road_accidents_india/README.md) &bull; [Power Query Guide](./project2_road_accidents_india/dashboard/power_query_steps.md) |
| **3** | **Indian Analytics Job Market & Skill Extraction** | Python, Pandas, Regex NLP, Power BI (M:N DAX) | Built an Adzuna API & regex skill-extraction pipeline mapping 16 tool-alias groups across 7 metros with an M:N bridge-table DAX model. | [Project 3 Docs](./project3_job_market_analysis/README.md) &bull; [DAX & M Guide](./project3_job_market_analysis/dashboard/dax_and_m_code.md) |
| **4** | **Mobile Game A/B Test Analysis — Cookie Cats** | Python, SciPy, Statsmodels, Bootstrap | Audited 90k+ players (SRM `p=0.0086`, outlier filter); proved moving gate to Level 40 cut 7-day retention by **0.82% pts** (`p=0.0016 < 0.025` Bonferroni), rejecting rollout. | [Project 4 Memo](./project4_ab_test_cookie_cats/README.md) |

---

# Project 1: Olist E-Commerce Logistics & Customer Satisfaction Analysis
### Autonomous Data Engineering, Advanced SQL, Star Schema & Power BI Audit

[![Python](https://img.shields.io/badge/Python-3.14-blue.svg)](https://www.python.org/)
[![Database](https://img.shields.io/badge/Database-SQLite%203.50-green.svg)](https://www.sqlite.org/)
[![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema%20Ready-yellow.svg)](https://powerbi.microsoft.com/)
[![Excel Audit](https://img.shields.io/badge/Excel-openpyxl%20Audit%20Workbook-darkgreen.svg)](https://openpyxl.readthedocs.io/)

---

## 1. Executive Summary & Quantified Resume Bullet

### Quantified Resume Bullet
> **"Engineered an end-to-end analytical data pipeline for 100k+ e-commerce orders using SQL and Power BI, resolving a multi-payment Cartesian join trap that inflated revenue by R\$617k (+4.5%); demonstrated late deliveries caused a 1.72-star rating drop (4.29 to 2.57) concentrated across 5 states, and built an automated Excel SQL baseline & join-trap audit template with blank Power BI paste-in slots for live parity verification."**

---

## 2. Business Problem & Context

**Olist** operates the largest e-commerce department store marketplace in Brazil, connecting small merchants across the nation to major marketplace channels (Mercado Livre, B2W, Amazon Brazil). 

### Core Business Inquiries:
1. **SLA & Customer Satisfaction**: Exactly how severely does delivery delay penalize customer review scores, and what is the customer satisfaction drop?
2. **Logistics Bottlenecks**: Which geographic routes and customer states suffer the highest delivery failure rates, and where is revenue most exposed?
3. **Cohort Retention Trap vs NPS Reality**: Does late delivery kill repeat customer retention? (Empirical analysis confirms only **3.0%** of Olist customers ever buy twice; thus, delivery failure primarily impacts initial brand reputation and review scores rather than repeat retention).

---

## 3. Data Architecture & Handling Technical Traps

The dataset consists of **9 relational CSV files** (~100,000 orders spanning 2016 to 2018).

```mermaid
erDiagram
    dim_date ||--o{ fact_orders : "order_purchase_date"
    dim_customers ||--o{ fact_orders : "customer_id"
    fact_orders ||--o{ fact_order_items : "order_id"
    dim_sellers ||--o{ fact_order_items : "seller_id"
    dim_products ||--o{ fact_order_items : "product_id"
    
    fact_orders {
        string order_id PK
        string customer_id FK
        string customer_unique_id
        date order_purchase_date FK
        string order_status
        float merchandise_revenue
        float freight_revenue
        float total_order_value
        float total_payment_value
        int is_late_delivery
        float actual_delivery_days
        float days_delay_vs_estimate
        int review_score
    }
    
    fact_order_items {
        string order_id FK
        int order_item_id
        string product_id FK
        string seller_id FK
        float price
        float freight_value
    }
```

### Critical Interview Traps & Technical Resolutions:

| Trap | Risk / Pitfall | Technical Resolution in Pipeline |
|---|---|---|
| **1. Cartesian Join Trap** | Joining `order_items` directly to `order_payments` causes row multiplication (multi-item orders $\times$ multi-installment splits), inflating revenue by **+4.54% (R\$617,471 phantom revenue)**. | Pre-aggregated `raw_order_payments` and `raw_order_items` to the single `order_id` grain in CTEs/views *before* joining into `fact_orders`. |
| **2. Customer ID Grain Mismatch** | `customer_id` is an ephemeral transaction key generated per checkout. Evaluating retention on `customer_id` falsely yields 0% repeat rate. | Mapped `customer_unique_id` (the actual human individual) to accurately measure customer lifetime frequency and cohort retention. |
| **3. Duplicate Order Reviews** | Some orders contain 2-3 customer reviews or survey edits, multiplying order fact rows. | Deduplicated in SQL and Power Query using `ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY review_answer_timestamp DESC)` to isolate the most recent rating. |
| **4. Portuguese Categorization** | Product category names are in Portuguese with snake_case (`relogios_presentes`, `cama_mesa_banho`). | Performed left join mapping to English translation table with proper case formatting and fallback logic for unclassified items. |
| **5. Analysis Date Window** | 2016 is sparse (only 329 orders in Oct launch), and late 2018 is truncated (stops abruptly in Oct 2018). | Filtered core time-series queries and MoM growth models to the **20 complete, continuous months: Jan 2017 through Aug 2018**. |

---

## 4. Empirical Findings Summary

All figures are calculated directly from `data/olist.db` via `scripts/run_sql_analysis.py`:

### A. Scale & Overall Financials
- **Total Orders Recorded**: 99,441
- **Delivered Orders Analyzed**: 96,478 (97.02% completion rate)
- **True Merchandise Revenue**: **R\$13,591,643.70**
- **Total Freight Revenue**: **R\$2,251,909.54** (`16.57%` of merchandise revenue; gross w/ freight **R\$15,843,553.24**)
- **Average Order Value (AOV)**: **R\$136.68**
- **Unique Consumers**: 93,358 delivered (96,096 total)

### B. Delivery Lead Time & The Review Penalty
- **On-Time Deliveries**: 88,649 orders (**91.89%** of delivered orders)
  - Average lead time: **10.9 days** (delivered **13.0 days ahead** of estimated date)
  - Average Review Score: **4.29 / 5.00 stars**
  - **62.1%** 5-star ratings | Only **6.6%** 1-star ratings
- **Late Deliveries**: 7,827 orders (**8.11%** of delivered orders)
  - Average lead time: **31.5 days** (**9.6 days overdue** past promised date)
  - Average Review Score: **2.57 / 5.00 stars**
  - **46.2%** 1-star ratings among reviewed late orders (**45.2%** incl. unreviewed late orders — nearly 1 in every 2 late customers gives a 1-star review)
- **The Customer Satisfaction Gap**: **-1.72 stars** drop when delivery is delayed.

```
Delivery Lead Time vs Review Score:
┌─────────────────────┬──────────────┬──────────────┬──────────────┬──────────────┐
│ Outcome             │ Order Share  │ Avg Days     │ Avg Review   │ 1-Star Pct   │
├─────────────────────┼──────────────┼──────────────┼──────────────┼──────────────┤
│ On-Time Delivery    │ 91.89%       │ 10.9 days    │ 4.29 stars   │  6.6%        │
│ Late Delivery       │  8.11%       │ 31.5 days    │ 2.57 stars   │ 45.2%        │
│ Satisfaction Drop   │  -           │ +20.6 days   │ -1.72 stars  │ +38.6% pts   │
└─────────────────────┴──────────────┴──────────────┴──────────────┴──────────────┘
```

### C. Geographic Delivery Bottlenecks
While southeastern states account for most volume, late deliveries concentrate heavily in northern/northeastern states and Rio de Janeiro:

1. **Rio de Janeiro (`RJ`) — High-Volume Bottleneck**:
   - 12,350 delivered orders with **1,664 late deliveries (13.47% late rate)**.
   - Represents **R\$1,759,651.13** in merchandise revenue exposed to severe delivery friction.
2. **Maranhão (`MA`) — Highest Failure Rate**:
   - **19.67% late delivery rate**; average lead time of 21.6 days; average review score drops to 3.83.
3. **Ceará (`CE`) & Bahia (`BA`)**:
   - Ceará: **15.32% late delivery rate** (21.3 days lead time).
   - Bahia: **14.04% late delivery rate** (457 late orders, R\$493k GMV).

### D. Cohort Retention Empirical Verification
- **Total Unique Customers**: 93,358
- **One-Time Purchasers**: 90,557 (**97.00%**)
- **Repeat Purchasers ($\ge$ 2 orders)**: 2,801 (**3.00%**)
- **Maximum Orders by Single Person**: 15 orders
- **First-Delivered-Order Repeat Split (On-Time vs. Late)** *(following reader feedback — `order_status = 'delivered'` with non-null delivery date)*:
  - **On-Time first delivered order**: `2,609 / 85,745` repeat (**3.04%**)
  - **Late first delivered order**: `192 / 7,605` repeat (**2.52%**)
  - **Difference**: **−0.52 pp (−17.0% relative)**, `z = −2.54`, `p = 0.011`, 95% CI `[−0.89%, −0.15%]`
  - **Right-censoring check** (first order `≤ Feb 2018`, `≥ 6 mo` follow-up): **4.04%** (`2,073 / 51,257`) vs **3.19%** (`136 / 4,266`) → **−0.86 pp (−21.2% relative)**, `p = 0.0060`
  - **All-status `≥ 2` orders check**: **3.23%** vs **2.74%** (`p = 0.018`)
- **Key Business Takeaway**: In **relative terms**, late first orders significantly reduce repeat purchases (−17.0% overall; −21.2% with ≥6 months follow-up). In **absolute terms** on a 3% baseline, review-score damage, brand trust, and marketing CAC waste remain the larger lever. *(Caveat: observational cut not adjusted for state, category, or peak months.)*

---

## 5. Repository Structure

```
├── data/                                # Raw and processed data
│   ├── olist.db                         # SQLite analytical database
│   ├── brazilian-ecommerce.zip          # Kaggle archive (ignored by git)
│   └── *.csv                            # 9 raw CSV tables
├── sql/                                 # Production SQL scripts
│   ├── 01_order_fact_table.sql          # Join trap fix & fact table creation
│   ├── 02_advanced_queries.sql          # LAG(), RANK(), NTILE() RFM segmentation
│   └── 03_cohort_analysis.sql           # Monthly cohort retention analysis
├── dashboard/                           # Power BI modeling & Excel reconciliation
│   ├── dax_and_power_query.md           # M code, DAX measures, & visual design
│   ├── olist_sql_reconciliation.xlsx    # Formatted openpyxl audit workbook
│   └── clean_star_schema/               # Conformed facts and dimensions (CSV)
│       ├── fact_orders.csv
│       ├── fact_order_items.csv
│       ├── dim_customers.csv
│       ├── dim_sellers.csv
│       ├── dim_products.csv
│       └── dim_date.csv
├── scripts/                             # Automation pipeline scripts
│   ├── download_data.py                 # Kaggle API authenticated downloader
│   ├── ingest_database.py               # SQLite bulk ingestion & schema builder
│   ├── run_sql_analysis.py              # Advanced SQL query runner
│   └── excel_reconciliation.py          # openpyxl spreadsheet builder
├── docs/                                # Documentation & analysis
│   └── README.md                        # Complete project documentation
├── notebooks/                           # Reserved for exploratory notebooks
├── .gitignore                           # Git ignore rules (.env, *.db, *.zip)
└── README.md                            # Project overview
```

---

## 6. Reproducibility Guide

```bash
# 1. Download data and extract CSVs from Kaggle
python scripts/download_data.py

# 2. Ingest raw CSVs, apply type enforcement, build indexes, and create fact_orders
python scripts/ingest_database.py

# 3. Run advanced SQL analysis and verify metrics
python scripts/run_sql_analysis.py

# 4. Generate formatted Excel reconciliation sheet
python scripts/excel_reconciliation.py
```

