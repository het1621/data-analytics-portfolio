# Power Query (M Code) Pipeline & Power Pivot Data Model Specification

> **Project 2**: Indian Public Data Analysis — Ministry of Road Transport & Highways (MoRTH) Road Accidents (2018–2022)  
> **Target Tool**: Microsoft Excel (Power Query + Power Pivot Data Model)  
> **Workflow**: Multi-Year Folder Ingestion, Dynamic State Standardization, Per-Capita Normalization, & Star Schema Setup  

---

## 1. Overview of the Power Query Pipeline

Because government data files across multiple annual reports have changing schemas, historical state renamings, and administrative reorganizations (Telangana bifurcation, Dadra & Nagar Haveli and Daman & Diu merger, Ladakh split), this pipeline automates:
1. **Folder-based ingestion**: Appending multi-year annual report CSVs dynamically.
2. **Administrative standardization**: Mapping disparate state spellings to official Survey of India / Census names.
3. **Per-capita normalization**: Joining state projected populations to eliminate raw volume bias.
4. **Data model loading**: Loading directly into Excel's Data Model (Power Pivot) with relationships.

---

## 2. Power Query (M Code) Scripts

### Step 1: State Name Standardization Mapping Query (`Dim_StateMapping`)
Create a new blank query named **`Dim_StateMapping`**:
```powerquery
let
    Source = Csv.Document(File.Contents(FolderLocation & "\data\state_name_mapping.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TrimmedText = Table.TransformColumns(PromotedHeaders, {
        {"Raw_Input_Name", Text.Trim, type text},
        {"Standard_State_Name", Text.Trim, type text}
    }),
    SelectedCols = Table.SelectColumns(TrimmedText, {"Raw_Input_Name", "Standard_State_Name"})
in
    SelectedCols
```

---

### Step 2: Population Reference Dimension (`Dim_Population`)
Create a new blank query named **`Dim_Population`**:
```powerquery
let
    Source = Csv.Document(File.Contents(FolderLocation & "\data\raw_state_population.csv"), [Delimiter=",", Columns=2, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TrimmedState = Table.TransformColumns(PromotedHeaders, {{"State_UT", Text.Trim, type text}}),
    TypedCols = Table.TransformColumnTypes(TrimmedState, {
        {"State_UT", type text},
        {"Projected_Population_2021", Int64.Type}
    })
in
    TypedCols
```

---

### Step 3: Multi-Year Annual Reports Folder Append & Transformation (`Fact_Road_Accidents`)
Create a new blank query named **`Fact_Road_Accidents`**:
```powerquery
let
    // 1. Ingest all annual report files from folder
    SourceFolder = Folder.Files(FolderLocation & "\data\raw_morth_annual_reports"),
    FilterCSV = Table.SelectRows(SourceFolder, each ([Extension] = ".csv")),
    
    // 2. Parse CSV binary streams
    TransformFiles = Table.AddColumn(FilterCSV, "CustomCSV", each Csv.Document([Content], [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.None])),
    SelectContent = Table.SelectColumns(TransformFiles, {"CustomCSV"}),
    ExpandedCSV = Table.ExpandTableColumn(SelectContent, "CustomCSV", {"Column1", "Column2", "Column3", "Column4", "Column5"}),
    
    // 3. Promote Headers & Filter header repeated rows
    PromotedHeaders = Table.PromoteHeaders(ExpandedCSV, [PromoteAllScalars=true]),
    CleanRows = Table.SelectRows(PromotedHeaders, each ([State_UT] <> "State_UT" and [State_UT] <> null and [State_UT] <> "")),
    
    // 4. Data Type Conversions
    TypedTable = Table.TransformColumnTypes(CleanRows,{
        {"State_UT", type text},
        {"Total_Accidents", Int64.Type},
        {"Persons_Killed", Int64.Type},
        {"Persons_Injured", Int64.Type},
        {"Reporting_Year", Int64.Type}
    }),
    
    // 5. Trim state names and resolve administrative anomalies via mapping table
    TrimmedState = Table.TransformColumns(TypedTable, {{"State_UT", Text.Trim, type text}}),
    MergedMapping = Table.NestedJoin(TrimmedState, {"State_UT"}, Dim_StateMapping, {"Raw_Input_Name"}, "StateMap", JoinKind.LeftOuter),
    ExpandedMapping = Table.ExpandTableColumn(MergedMapping, "StateMap", {"Standard_State_Name"}, {"Standard_State_Name"}),
    
    // Fallback: If no mapping match, keep original name
    AddedStandardState = Table.AddColumn(ExpandedMapping, "Clean_State_UT", each 
        if [Standard_State_Name] <> null and [Standard_State_Name] <> "" 
        then [Standard_State_Name] 
        else [State_UT], type text),
    
    // 6. Aggregate to handle historical fragment merges (e.g. DNH + DD before 2020 merger)
    GroupedTable = Table.Group(AddedStandardState, {"Clean_State_UT", "Reporting_Year"}, {
        {"Total_Accidents", each List.Sum([Total_Accidents]), Int64.Type},
        {"Persons_Killed", each List.Sum([Persons_Killed]), Int64.Type},
        {"Persons_Injured", each List.Sum([Persons_Injured]), Int64.Type}
    }),
    RenamedState = Table.RenameColumns(GroupedTable, {{"Clean_State_UT", "State_UT"}, {"Reporting_Year", "Year"}}),
    
    // 7. Merge Population Reference
    MergedPop = Table.NestedJoin(RenamedState, {"State_UT"}, Dim_Population, {"State_UT"}, "PopTable", JoinKind.LeftOuter),
    ExpandedPop = Table.ExpandTableColumn(MergedPop, "PopTable", {"Projected_Population_2021"}, {"Projected_Population_2021"}),
    
    // 8. Add Calculated Key Metrics
    // Fatality Severity Rate (Deaths per 100 Accidents)
    AddSeverity = Table.AddColumn(ExpandedPop, "Fatality_Severity_Rate", each 
        if [Total_Accidents] > 0 then Number.Round(([Persons_Killed] / [Total_Accidents]) * 100, 2) else 0.0, type number),
        
    // Accidents per 100k Population
    AddAccidentRate = Table.AddColumn(AddSeverity, "Accidents_Per_100k_Pop", each 
        if [Projected_Population_2021] <> null and [Projected_Population_2021] > 0 
        then Number.Round(([Total_Accidents] / [Projected_Population_2021]) * 100000, 2) else 0.0, type number),
        
    // Fatalities per 100k Population (Mortality Risk)
    AddFatalityRate = Table.AddColumn(AddAccidentRate, "Fatalities_Per_100k_Pop", each 
        if [Projected_Population_2021] <> null and [Projected_Population_2021] > 0 
        then Number.Round(([Persons_Killed] / [Projected_Population_2021]) * 100000, 2) else 0.0, type number)
in
    AddFatalityRate
```

---

## 3. Power Pivot Data Model Architecture

After executing the queries, click **Close & Load To... > Only Create Connection > Add this data to the Data Model**.

```mermaid
erDiagram
    Dim_State ||--o{ Fact_Road_Accidents : "State_UT"
    Dim_Year ||--o{ Fact_Road_Accidents : "Year"

    Fact_Road_Accidents {
        string State_UT FK
        int Year FK
        int Total_Accidents
        int Persons_Killed
        int Persons_Injured
        float Fatality_Severity_Rate
        float Accidents_Per_100k_Pop
        float Fatalities_Per_100k_Pop
    }

    Dim_State {
        string State_UT PK
        string Entity_Type
        int Projected_Population_2021
    }

    Dim_Year {
        int Year PK
    }
```

### Power Pivot Relationships
* `Fact_Road_Accidents[State_UT]` $\to$ `Dim_State[State_UT]` (Many-to-One `*:1`)
* `Fact_Road_Accidents[Year]` $\to$ `Dim_Year[Year]` (Many-to-One `*:1`)

---

## 4. Production DAX Measures for Excel Power Pivot

Create these measures inside the **`Fact_Road_Accidents`** table in Power Pivot:

```dax
// 1. Total Volume of Reported Accidents
Total Accidents = 
SUM(Fact_Road_Accidents[Total_Accidents])

// 2. Total Road Fatalities
Total Fatalities = 
SUM(Fact_Road_Accidents[Persons_Killed])

// 3. Total Persons Injured
Total Injured = 
SUM(Fact_Road_Accidents[Persons_Injured])

// 4. Fatality Severity Rate (Deaths per 100 Accidents)
Fatality Severity % = 
DIVIDE([Total Fatalities], [Total Accidents], 0)

// 5. Fatality Rate per 100,000 Population (Mortality Risk)
Fatality Rate Per 100k = 
DIVIDE([Total Fatalities] * 100000, SUM(Dim_State[Projected_Population_2021]), 0)

// 6. Year-over-Year Fatality Change %
YoY Fatality Growth % = 
VAR PrevYearFatalities = CALCULATE([Total Fatalities], DATEADD(Dim_Year[Date], -1, YEAR))
RETURN
    DIVIDE([Total Fatalities] - PrevYearFatalities, PrevYearFatalities, 0)
```

