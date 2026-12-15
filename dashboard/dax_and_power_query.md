# Power BI Modeling Specification: DAX, Power Query (M), & Star Schema Architecture

> **Project 1**: Brazilian E-Commerce Public Dataset by Olist  
> **Target Tool**: Power BI Desktop / Service  
> **Schema Design**: Kimball-Compliant Analytical Star Schema  

---

## 1. Star Schema Architecture

To deliver maximum query performance, eliminate circular dependencies, and prevent join-multiplication traps, the model is structured into a central fact table and four conforming dimension tables.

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

    dim_customers {
        string customer_id PK
        string customer_unique_id
        string customer_city
        string customer_state
    }

    dim_sellers {
        string seller_id PK
        string seller_city
        string seller_state
    }

    dim_products {
        string product_id PK
        string product_category_name_english
        string product_category_name_portuguese
        float product_weight_g
    }

    dim_date {
        date Date PK
        int Year
        string Quarter
        int MonthNumber
        string MonthName
        string YearMonth
        string DayOfWeek
        int IsWeekend
    }
```

### Relationship Matrix
| From Table (Many) | Foreign Key | To Table (One) | Primary Key | Cardinality | Cross Filter | Active |
|---|---|---|---|---|---|---|
| `fact_orders` | `customer_id` | `dim_customers` | `customer_id` | Many-to-One (*:1) | Single | Yes |
| `fact_orders` | `order_purchase_date` | `dim_date` | `Date` | Many-to-One (*:1) | Single | Yes |
| `fact_order_items` | `order_id` | `fact_orders` | `order_id` | Many-to-One (*:1) | Single | Yes |
| `fact_order_items` | `product_id` | `dim_products` | `product_id` | Many-to-One (*:1) | Single | Yes |
| `fact_order_items` | `seller_id` | `dim_sellers` | `seller_id` | Many-to-One (*:1) | Single | Yes |

---

## 2. Power Query (M Code) Transformations

Paste these scripts directly into Power BI's **Advanced Editor** (`Home > Transform Data > Advanced Editor`).

### A. Portuguese Category Translation & Product Cleansing (`dim_products`)
```powerquery
let
    // 1. Ingest raw products and translation reference
    SourceProducts = Csv.Document(File.Contents(DataFolder & "olist_products_dataset.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    HeaderProducts = Table.PromoteHeaders(SourceProducts, [PromoteAllScalars=true]),
    
    SourceTranslation = Csv.Document(File.Contents(DataFolder & "product_category_name_translation.csv"), [Delimiter=",", Columns=2, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    HeaderTranslation = Table.PromoteHeaders(SourceTranslation, [PromoteAllScalars=true]),
    
    // 2. Left Outer Join to map Portuguese categories to English
    MergedTranslation = Table.NestedJoin(HeaderProducts, {"product_category_name"}, HeaderTranslation, {"product_category_name"}, "TranslationTable", JoinKind.LeftOuter),
    ExpandedTranslation = Table.ExpandTableColumn(MergedTranslation, "TranslationTable", {"product_category_name_english"}, {"product_category_name_english"}),
    
    // 3. Fallback for null categories (unlabeled / missing)
    AddedCleanCategory = Table.AddColumn(ExpandedTranslation, "Category_English_Clean", each 
        if [product_category_name_english] <> null and [product_category_name_english] <> "" 
        then Text.Proper(Text.Replace([product_category_name_english], "_", " "))
        else if [product_category_name] <> null and [product_category_name] <> ""
        then Text.Proper(Text.Replace([product_category_name], "_", " "))
        else "Other / Uncategorized", type text),
        
    // 4. Data Type Enforcement
    TypedTable = Table.TransformColumnTypes(AddedCleanCategory,{
        {"product_id", type text},
        {"product_category_name", type text},
        {"Category_English_Clean", type text},
        {"product_weight_g", type number},
        {"product_length_cm", type number},
        {"product_height_cm", type number},
        {"product_width_cm", type number}
    }),
    SelectColumns = Table.SelectColumns(TypedTable, {"product_id", "Category_English_Clean", "product_category_name", "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"})
in
    SelectColumns
```

---

### B. Deduplicating Reviews (Order Grain Guarantee)
Orders in Olist can receive multiple reviews or updated surveys. To prevent row explosion in the fact table, we select the **most recent** survey response.

```powerquery
let
    Source = Csv.Document(File.Contents(DataFolder & "olist_order_reviews_dataset.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers,{
        {"review_id", type text},
        {"order_id", type text},
        {"review_score", Int64.Type},
        {"review_creation_date", type datetime},
        {"review_answer_timestamp", type datetime}
    }),
    
    // Sort descending by review_answer_timestamp
    SortedReviews = Table.Sort(Typed,{{"order_id", Order.Ascending}, {"review_answer_timestamp", Order.Descending}}),
    
    // Remove duplicate order_ids keeping the most recent review
    DedupedReviews = Table.Distinct(SortedReviews, {"order_id"}),
    SelectedCols = Table.SelectColumns(DedupedReviews, {"order_id", "review_id", "review_score", "review_creation_date", "review_answer_timestamp"})
in
    SelectedCols
```

---

### C. Conformed Dynamic Date Dimension Table (`dim_date`)
Continuous calendar generating standard business intelligence calendar fields from `2016-01-01` to `2018-12-31`.

```powerquery
let
    StartDate = #date(2016, 1, 1),
    EndDate = #date(2018, 12, 31),
    NumberOfDays = Duration.Days(EndDate - StartDate) + 1,
    DateList = List.Dates(StartDate, NumberOfDays, #duration(1, 0, 0, 0)),
    TableFromList = Table.FromList(DateList, Splitter.SplitByNothing(), {"Date"}, null, ExtraValues.Error),
    ChangedType = Table.TransformColumnTypes(TableFromList, {{"Date", type date}}),
    
    // Calendar Attributes
    InsertYear = Table.AddColumn(ChangedType, "Year", each Date.Year([Date]), Int64.Type),
    InsertQuarter = Table.AddColumn(InsertYear, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    InsertMonthNum = Table.AddColumn(InsertQuarter, "MonthNumber", each Date.Month([Date]), Int64.Type),
    InsertMonthName = Table.AddColumn(InsertMonthNum, "MonthName", each Date.MonthName([Date]), type text),
    InsertMonthShort = Table.AddColumn(InsertMonthName, "MonthShort", each Date.ToText([Date], "MMM"), type text),
    InsertYearMonth = Table.AddColumn(InsertMonthShort, "YearMonth", each Date.ToText([Date], "yyyy-MM"), type text),
    InsertYearMonthSort = Table.AddColumn(InsertYearMonth, "YearMonthSort", each Date.Year([Date]) * 100 + Date.Month([Date]), Int64.Type),
    InsertDayOfWeek = Table.AddColumn(InsertYearMonthSort, "DayOfWeek", each Date.DayOfWeekName([Date]), type text),
    InsertDayOfWeekNum = Table.AddColumn(InsertDayOfWeek, "DayOfWeekNumber", each Date.DayOfWeek([Date], Day.Monday) + 1, Int64.Type),
    InsertIsWeekend = Table.AddColumn(InsertDayOfWeekNum, "IsWeekend", each if Date.DayOfWeek([Date], Day.Monday) >= 5 then 1 else 0, Int64.Type)
in
    InsertIsWeekend
```

---

## 3. DAX Measures Library

Organize all measures into a dedicated **`_Measures`** table.

### Core Volume & Financials
```dax
// Total Gross Merchandise Value (merchandise price only)
Total Revenue = 
SUM(fact_orders[merchandise_revenue])

// Total Freight Value
Total Freight = 
SUM(fact_orders[freight_revenue])

// Total Order Value (Merchandise + Freight)
Total Gross Order Value = 
[Total Revenue] + [Total Freight]

// Total Order Transactions
Total Orders = 
DISTINCTCOUNT(fact_orders[order_id])

// Completed / Delivered Orders
Delivered Orders = 
CALCULATE(
    [Total Orders],
    fact_orders[order_status] = "delivered"
)

// Average Order Value (AOV)
AOV = 
DIVIDE([Total Revenue], [Total Orders], 0)

// Total Unique Customers (Actual People)
Total Unique Customers = 
DISTINCTCOUNT(fact_orders[customer_unique_id])
```

### Delivery SLA & Logistics Performance
```dax
// Late Deliveries (Actual Delivery Date > Estimated Date)
Late Deliveries Count = 
CALCULATE(
    [Delivered Orders],
    fact_orders[is_late_delivery] = 1
)

// On-Time Deliveries
On-Time Deliveries Count = 
CALCULATE(
    [Delivered Orders],
    fact_orders[is_late_delivery] = 0
)

// Late Delivery Percentage (% of delivered orders that failed SLA)
Late Delivery Rate % = 
DIVIDE([Late Deliveries Count], [Delivered Orders], 0)

// Average Actual Delivery Lead Time (Days)
Avg Delivery Days = 
AVERAGE(fact_orders[actual_delivery_days])

// Average Days Late When Delivery Misses SLA
Avg Days Overdue = 
CALCULATE(
    AVERAGE(fact_orders[days_delay_vs_estimate]),
    fact_orders[is_late_delivery] = 1
)
```

### Customer Satisfaction & Review Analysis
```dax
// Overall Average Review Score (1 to 5 Stars)
Avg Review Score = 
AVERAGE(fact_orders[review_score])

// Review Score on On-Time Deliveries
Avg Review Score (On-Time) = 
CALCULATE(
    [Avg Review Score],
    fact_orders[is_late_delivery] = 0
)

// Review Score on Late Deliveries
Avg Review Score (Late) = 
CALCULATE(
    [Avg Review Score],
    fact_orders[is_late_delivery] = 1
)

// The Satisfaction Gap (NPS Penalty caused by late shipping)
Review Score Satisfaction Gap = 
[Avg Review Score (On-Time)] - [Avg Review Score (Late)]
```

### Time Intelligence: Month-over-Month (MoM) Growth
```dax
// Prior Month Revenue
Prior Month Revenue = 
CALCULATE(
    [Total Revenue],
    DATEADD(dim_date[Date], -1, MONTH)
)

// Month-over-Month Revenue Growth Percentage
MoM Revenue Growth % = 
VAR CurrentRev = [Total Revenue]
VAR PrevRev = [Prior Month Revenue]
RETURN
    IF(
        ISBLANK(PrevRev),
        BLANK(),
        DIVIDE(CurrentRev - PrevRev, PrevRev)
    )

// Year-over-Year Revenue Growth (Valid for 2018 vs 2017)
YoY Revenue Growth % = 
VAR CurrentRev = [Total Revenue]
VAR LastYearRev = CALCULATE([Total Revenue], SAMEPERIODLASTYEAR(dim_date[Date]))
RETURN
    IF(
        ISBLANK(LastYearRev),
        BLANK(),
        DIVIDE(CurrentRev - LastYearRev, LastYearRev)
    )
```

---

## 4. Power BI Multi-Page Dashboard Specifications

### Page 1: Executive Overview
* **Goal**: High-level financial KPIs, revenue growth, and SLA compliance.
* **Header KPI Cards**:
  - `[Total Revenue]` (formatted as currency: R\$13.5M+)
  - `[Total Orders]` (formatted integer: ~100k)
  - `[AOV]` (formatted currency: R\$137)
  - `[Late Delivery Rate %]` (formatted percentage: ~7.5% - 8.0%)
  - `[Avg Review Score]` (formatted decimal: 4.08 / 5.00)
* **Visual 1 (Area / Column Chart)**: Monthly Revenue & `[MoM Revenue Growth %]` over `dim_date[YearMonth]`.
* **Visual 2 (Bar Chart)**: Top 10 Product Categories by `[Total Revenue]`.
* **Visual 3 (Choropleth Map / Shape Map)**: Customer States shaded by `[Total Revenue]` with tooltip showing `[Late Delivery Rate %]`.

---

### Page 2: Delivery Performance & SLA Breakdown
* **Goal**: Identify geographic and logistical bottlenecks causing late shipments.
* **Visual 1 (Matrix / Heatmap)**:
  - Rows: `dim_sellers[seller_state]` (Top origins: SP, PR, MG, RJ)
  - Columns: `dim_customers[customer_state]` (Destinations)
  - Values: `[Late Delivery Rate %]` (Conditional formatting: Red > 15%, Amber 8-15%, Green < 8%)
* **Visual 2 (Histogram / Clustered Bar)**:
  - Bins of `actual_delivery_days` (0-5 days, 6-10 days, 11-15 days, 16-25 days, 25+ days) vs Count of Orders.
* **Visual 3 (Scatter Plot)**:
  - X-Axis: `estimated_delivery_days`
  - Y-Axis: `actual_delivery_days`
  - Reference Line: `Y = X` (points above line represent late deliveries).

---

### Page 3: Customer Satisfaction & Review Impact
* **Goal**: Empirically prove how delivery delays destroy customer satisfaction ratings.
* **Hero Visual (Clustered Column Chart)**:
  - X-Axis: Delivery Status (`On-Time` vs `Late`)
  - Y-Axis: `[Avg Review Score]` (Shows the stark drop: ~4.25 stars on-time vs ~2.20 stars late).
* **Visual 2 (Line Chart)**:
  - X-Axis: `fact_orders[days_delay_vs_estimate]` (binned: On-Time, 1-3 days late, 4-7 days late, 8-14 days late, 15+ days late).
  - Y-Axis: `[Avg Review Score]`.
* **Visual 3 (100% Stacked Bar)**:
  - Review score distribution (1 star to 5 stars) split by Delivery Outcome (`On-Time` vs `Late`).
  - *Finding*: Over 60% of late orders receive 1-star ratings!

---

### Page 4: Seller & Category Drill-Down
* **Goal**: Pinpoint specific underperforming sellers and categories for vendor management intervention.
* **Visual 1 (Interactive Table / Matrix)**:
  - Columns: `Seller ID`, `Seller City`, `Seller State`, `Total Revenue`, `Total Orders`, `[Late Delivery Rate %]`, `[Avg Review Score]`.
  - Filter: Show only sellers with >= 50 orders, sorted by `[Late Delivery Rate %]` DESC.
* **Visual 2 (Scatter Plot - Seller Risk Quadrant)**:
  - X-Axis: `[Total Revenue]` (Log scale)
  - Y-Axis: `[Late Delivery Rate %]`
  - Quadrant 1 (Top Right): High Revenue, High Late % = **Critical Business Threat**.

