# Power BI Implementation Guide: DAX Measures, Power Query (M Code), & Data Model

> **Project 3**: Indian Job Market Analysis — Data, BI, and Business Analyst Roles  
> **Target Tool**: Microsoft Power BI Desktop / Service  
> **Schema Design**: Normalized Kimball Star Schema with Bridge Table for Many-to-Many Skill Associations  

---

## 1. Relational Data Model Architecture

Job postings exhibit a **many-to-many ($M:N$)** relationship with technical skills (a single job requests multiple skills; a single skill appears in thousands of jobs). To ensure optimal performance and avoid bi-directional filter degradation, the model incorporates a normalized bridge table and a disconnected secondary skill dimension for dynamic co-occurrence calculations.

```mermaid
erDiagram
    Dim_City ||--o{ Fact_Job_Postings : "city"
    Dim_Experience ||--o{ Fact_Job_Postings : "Experience_Level"
    Fact_Job_Postings ||--o{ Bridge_Job_Skills : "job_id"
    Dim_Skill ||--o{ Bridge_Job_Skills : "Skill_Name"
    Dim_Secondary_Skill ||..o{ Bridge_Job_Skills : "Disconnected Slicer"

    Fact_Job_Postings {
        string job_id PK
        string raw_title
        string Standard_Role
        string company
        string city FK
        string Experience_Level FK
        float salary_lakhs
        int has_salary
        datetime created_at
        int Skills_Count
    }

    Bridge_Job_Skills {
        string job_id FK
        string Skill_Name FK
    }

    Dim_Skill {
        string Skill_Name PK
        string Category
    }

    Dim_Secondary_Skill {
        string Secondary_Skill_Name PK
    }

    Dim_City {
        string city PK
        string Region
        string Tech_Hub_Tier
    }

    Dim_Experience {
        string Experience_Level PK
        int Sort_Order
    }
```

### Relationship Matrix
| From Table | Column | To Table | Column | Cardinality | Filter Direction | Active |
|---|---|---|---|---|---|---|
| `Fact_Job_Postings` | `city` | `Dim_City` | `city` | Many-to-One (*:1) | Single | Yes |
| `Fact_Job_Postings` | `Experience_Level` | `Dim_Experience` | `Experience_Level` | Many-to-One (*:1) | Single | Yes |
| `Bridge_Job_Skills` | `job_id` | `Fact_Job_Postings` | `job_id` | Many-to-One (*:1) | Single | Yes |
| `Bridge_Job_Skills` | `Skill_Name` | `Dim_Skill` | `Skill_Name` | Many-to-One (*:1) | Both (or via DAX) | Yes |
| `Dim_Secondary_Skill` | `Secondary_Skill_Name` | *None (Disconnected)* | - | N/A | None | No |

---

## 2. Power Query (M Code) Transformations

Paste these scripts into Power BI's **Advanced Editor** (`Home > Transform Data > Advanced Editor`).

### A. Ingestion of Clean Postings (`Fact_Job_Postings`)
```powerquery
let
    Source = Csv.Document(File.Contents(FolderLocation & "\dashboard\clean_job_postings.csv"), [Delimiter=",", Columns=27, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders,{
        {"job_id", type text},
        {"raw_title", type text},
        {"Standard_Role", type text},
        {"company", type text},
        {"city", type text},
        {"Experience_Level", type text},
        {"has_salary", Int64.Type},
        {"salary_lakhs", type number},
        {"Skills_Count", Int64.Type}
    }),
    SelectColumns = Table.SelectColumns(TypedTable, {"job_id", "raw_title", "Standard_Role", "company", "city", "Experience_Level", "has_salary", "salary_lakhs", "Skills_Count"})
in
    SelectColumns
```

---

### B. Relational Bridge Table Ingestion (`Bridge_Job_Skills`)
```powerquery
let
    Source = Csv.Document(File.Contents(FolderLocation & "\dashboard\bridge_job_skills.csv"), [Delimiter=",", Columns=2, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders,{
        {"job_id", type text},
        {"Skill_Name", type text}
    })
in
    TypedTable
```

---

### C. Dimension Tables Setup
```powerquery
// Dim_Skill
let
    Source = Bridge_Job_Skills,
    DistinctSkills = Table.Distinct(Table.SelectColumns(Source, {"Skill_Name"})),
    AddCategory = Table.AddColumn(DistinctSkills, "Category", each 
        if List.Contains({"SQL", "ETL", "Snowflake"}, [Skill_Name]) then "Database & Pipelines"
        else if List.Contains({"Power BI", "Tableau", "Looker"}, [Skill_Name]) then "BI & Visualization"
        else if List.Contains({"Python", "R"}, [Skill_Name]) then "Programming & Scripting"
        else if List.Contains({"AWS", "Azure", "GCP"}, [Skill_Name]) then "Cloud Infrastructure"
        else if List.Contains({"Statistics", "Machine Learning"}, [Skill_Name]) then "Advanced Analytics"
        else "Business & Tools", type text)
in
    AddCategory

// Dim_Secondary_Skill (Disconnected dimension for co-occurrence matrix)
let
    Source = Dim_Skill,
    SelectCol = Table.SelectColumns(Source, {"Skill_Name"}),
    RenameCol = Table.RenameColumns(SelectCol, {{"Skill_Name", "Secondary_Skill_Name"}})
in
    RenameCol
```

---

## 3. Production DAX Measures Library

Organize all measures into a dedicated **`_Measures`** table.

### Core Posting Volume & Transparency
```dax
// 1. Total Unique Job Postings
Total Job Postings = 
DISTINCTCOUNT(Fact_Job_Postings[job_id])

// 2. Postings Disclosing Salary
Postings With Disclosed Salary = 
CALCULATE(
    [Total Job Postings],
    Fact_Job_Postings[has_salary] = 1
)

// 3. Salary Disclosure Rate (%)
Salary Disclosure Rate % = 
DIVIDE([Postings With Disclosed Salary], [Total Job Postings], 0)

// 4. Average Number of Skills per Job
Avg Skills per Posting = 
AVERAGE(Fact_Job_Postings[Skills_Count])
```

---

### Skill Demand & Penetration Rates
```dax
// 5. Total Postings Requesting the Active Skill
Skill Postings Count = 
CALCULATE(
    [Total Job Postings],
    USERELATIONSHIP(Bridge_Job_Skills[job_id], Fact_Job_Postings[job_id])
)

// 6. Skill Penetration Rate (% of jobs demanding this skill)
Skill Penetration % = 
VAR TotalAllJobs = CALCULATE([Total Job Postings], ALL(Fact_Job_Postings))
RETURN
    DIVIDE([Skill Postings Count], TotalAllJobs, 0)

// 7. Context-Aware Penetration (Respects City & Experience Slicers)
Filtered Skill Penetration % = 
VAR TotalFilteredJobs = CALCULATE([Total Job Postings], ALLSELECTED(Dim_Skill))
RETURN
    DIVIDE([Skill Postings Count], TotalFilteredJobs, 0)
```

---

### Dynamic Skill Co-Occurrence Logic
*When a primary skill is selected in the main visual and a secondary skill is selected from `Dim_Secondary_Skill`, this calculates how often both appear together.*

```dax
// 8. Dynamic Co-Occurrence Count
Skill Co-Occurrence Count = 
VAR SelectedPrimarySkill = SELECTEDVALUE(Dim_Skill[Skill_Name])
VAR SelectedSecondarySkill = SELECTEDVALUE(Dim_Secondary_Skill[Secondary_Skill_Name])

VAR JobsWithPrimary = 
    CALCULATETABLE(
        VALUES(Bridge_Job_Skills[job_id]),
        Bridge_Job_Skills[Skill_Name] = SelectedPrimarySkill
    )

VAR JobsWithSecondary = 
    CALCULATETABLE(
        VALUES(Bridge_Job_Skills[job_id]),
        Bridge_Job_Skills[Skill_Name] = SelectedSecondarySkill
    )

VAR CoOccurringJobs = 
    INTERSECT(JobsWithPrimary, JobsWithSecondary)

RETURN
    IF(
        SelectedPrimarySkill == SelectedSecondarySkill,
        BLANK(),
        COUNTROWS(CoOccurringJobs)
    )

// 9. Co-Occurrence Attachment Rate (%)
// Given a job requires Skill A, what % also demands Skill B?
Co-Occurrence Attachment Rate % = 
VAR PrimaryJobsCount = [Skill Postings Count]
VAR CoCount = [Skill Co-Occurrence Count]
RETURN
    DIVIDE(CoCount, PrimaryJobsCount, 0)
```

---

### Compensation & Skill Salary Premiums
```dax
// 10. Average Stated Annual Salary (in Lakhs INR)
Avg Stated Salary (Lakhs) = 
CALCULATE(
    AVERAGE(Fact_Job_Postings[salary_lakhs]),
    Fact_Job_Postings[has_salary] = 1
)

// 11. Median Stated Annual Salary (in Lakhs INR)
Median Stated Salary (Lakhs) = 
CALCULATE(
    MEDIAN(Fact_Job_Postings[salary_lakhs]),
    Fact_Job_Postings[has_salary] = 1
)

// 12. Skill Salary Premium %
// (Avg salary of jobs requiring Skill X minus market baseline) / market baseline
Skill Salary Premium % = 
VAR SkillAvgSalary = [Avg Stated Salary (Lakhs)]
VAR MarketAvgSalary = CALCULATE([Avg Stated Salary (Lakhs)], ALL(Fact_Job_Postings), ALL(Dim_Skill))
RETURN
    DIVIDE(SkillAvgSalary - MarketAvgSalary, MarketAvgSalary, 0)
```

---

## 4. Multi-Page Dashboard Visual Specifications

### Page 1: India Analyst Landscape & Skill Demand
* **Header Cards**: `[Total Job Postings]`, `[Salary Disclosure Rate %]`, `[Avg Stated Salary (Lakhs)]`, `[Avg Skills per Posting]`.
* **Visual 1 (Horizontal Bar Chart)**: `Dim_Skill[Skill_Name]` vs `[Skill Penetration %]` (Ranked descending: SQL, Python, Power BI, Tableau, Excel).
* **Visual 2 (Clustered Column Chart)**: `Dim_Experience[Experience_Level]` vs `[Skill Postings Count]` grouped by top 4 tools (SQL, Power BI, Python, Excel).
* **Visual 3 (Treemap / Donut)**: Postings by `Standard_Role` (Data Analyst vs BI Analyst vs Business Analyst).

---

### Page 2: Skill Co-Occurrence Matrix & Tool Ecosystems
* **Matrix Visual (The Ecosystem Grid)**:
  - Rows: `Dim_Skill[Skill_Name]` (Primary Skill)
  - Columns: `Dim_Secondary_Skill[Secondary_Skill_Name]` (Secondary Skill)
  - Values: `[Skill Co-Occurrence Count]` and `[Co-Occurrence Attachment Rate %]`
  - Conditional Formatting: Background color gradient from light blue to dark navy.
* **Key Takeaway Display**: Highlights top pairings:
  - **SQL + Power BI**: 46.5% co-occurrence
  - **SQL + Python**: 50.6% co-occurrence
  - **SQL + Excel**: 34.3% co-occurrence

---

### Page 3: City Specialization & Compensation Explorer
* **Visual 1 (Heatmap Matrix)**:
  - Rows: `Dim_City[city]` (Bangalore, Mumbai, Delhi, Hyderabad, Pune, Chennai, Ahmedabad)
  - Columns: `Dim_Skill[Skill_Name]`
  - Values: `[Filtered Skill Penetration %]`
* **Visual 2 (Scatter Plot - Skill Market Value)**:
  - X-Axis: `[Skill Penetration %]` (Demand Volume)
  - Y-Axis: `[Avg Stated Salary (Lakhs)]` (Compensation)
  - Bubble Size: `[Skill Postings Count]`
  - Quadrant 1 (Top Right): High Demand + High Pay (AWS, Snowflake, Python).

