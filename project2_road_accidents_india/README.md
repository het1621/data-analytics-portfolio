# Project 2: Indian Public Data Analysis — Road Accidents & Fatality Severity (2018–2022)
### Data Standardization, Dynamic Array Modeling, Budget Scenario Simulation & Power Query Pipeline

[![Python](https://img.shields.io/badge/Python-3.14-blue.svg)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/Pandas-3.1.1-darkblue.svg)](https://pandas.pydata.org/)
[![Excel](https://img.shields.io/badge/Excel-Dynamic%20Arrays%20%28LET%2C%20FILTER%2C%20XLOOKUP%29-green.svg)](https://www.microsoft.com/excel)
[![Power Query](https://img.shields.io/badge/Power%20Query-M%20Code%20Pipeline-orange.svg)](https://powerbi.microsoft.com/power-query/)

---

## 1. Executive Summary & Quantified Resume Bullet

### Quantified Resume Bullet
> **"Analyzed 5 years of state-wise road accident data (2.16M accidents, 752k fatalities across 36-entity CSV sums; MoRTH headline PDF cites 770k+) across 36 Indian states/UTs using Python and Advanced Excel; identified an 8.4× fatality severity gap between high-reporting states (Kerala 9.8%, TN 22.6%) vs under-reported corridors (Bihar 82.4%, Punjab 76.5%), and modeled a ₹1,000 Cr targeted intervention saving 4,112 lives annually at ₹24.32L per life."**

---

## 2. Core Policy Problem & Business Context

According to the Ministry of Road Transport and Highways (MoRTH), India accounts for approximately **11% of all global road crash fatalities** despite possessing only 1% of the world's motor vehicles. Over **1.68 lakh individuals lost their lives** on Indian roads in 2022 alone.

### Central Policy Questions:
1. **The Volume vs. Severity Paradox**: Why do states with the highest raw accident counts (e.g., Tamil Nadu, Kerala) exhibit relatively low death rates per accident, while states with lower raw counts (e.g., Bihar, Punjab) exhibit catastrophic fatality rates?
2. **Per-Capita Risk Normalization**: Which states pose the highest mortality risk per 100,000 citizens once normalized against Census population projections?
3. **Targeted Capital Allocation**: If a state or central road-safety intervention fund of **₹1,000 Crore** is deployed, which states yield the highest return on life-saving capital?

---

## 3. Data Architecture & Handling Administrative Anomalies

The data was compiled from official MoRTH annual reports (*"Road Accidents in India"* 2018–2022), parliamentary releases from the Press Information Bureau (PIB), and the Ministry of Health & Family Welfare (MoHFW) Technical Group on Population Projections.

```
Data Cleaning & Normalization Pipeline:
┌─────────────────────────┐       ┌─────────────────────────┐
│ Raw Multi-Year MoRTH    │       │ Census / MoHFW State    │
│ Annual Reports (5 CSVs) │       │ Population Projections  │
└───────────┬─────────────┘       └───────────┬─────────────┘
            │                                 │
            ▼                                 │
┌─────────────────────────┐                   │
│ State Name Standardizer │                   │
│ (Mapping Dict & Normal.)│                   │
└───────────┬─────────────┘                   │
            │                                 │
            ▼                                 ▼
┌───────────────────────────────────────────────────────────┐
│ Multi-Year Merge & Metric Engine (Pandas / Power Query)   │
│ • Fatality Severity Rate: (Fatalities / Accidents) * 100  │
│ • Accident Rate per 100k: (Accidents / Population) * 100k │
│ • Mortality Rate per 100k: (Fatalities / Pop) * 100k      │
└───────────────────────────┬───────────────────────────────┘
                            ▼
┌───────────────────────────────────────────────────────────┐
│ Advanced Excel Model (Dynamic Arrays: FILTER, XLOOKUP, LET│
│ Scenario Policy Model: ₹1,000 Cr Budget Allocation Sheet  │
└───────────────────────────────────────────────────────────┘
```

### Critical Anomalies Handled in Python & Power Query:
1. **Telangana Bifurcation**: Telangana was carved out of Andhra Pradesh in June 2014. Multi-year data after 2014 treats both entities independently, preventing historical double-counting.
2. **Dadra & Nagar Haveli and Daman & Diu Merger**: Merged into a single Union Territory on January 26, 2020. Pre-2020 separate report rows were aggregated into the post-2020 combined territory for continuous time-series comparison.
3. **Jammu & Kashmir and Ladakh Reorganization**: Ladakh was carved out of J&K in August/October 2019. Pre-2020 entries recorded under J&K are accounted for, and post-2020 entries are tracked distinctly.
4. **Official State Renamings**: Mapped `Orissa` $\to$ `Odisha`, `Uttaranchal` $\to$ `Uttarakhand`, `Pondicherry` $\to$ `Puducherry`, and normalized ampersand variants (`&` vs `and`).

---

## 4. Ranked State Findings (Latest Reporting Year: 2022)

### A. Top 15 States by Fatality Severity (Deaths per 100 Accidents)
*Fatality Severity measures the lethality of reported crashes.*

| Rank | State / UT | Total Accidents (2022) | Persons Killed (2022) | Fatality Severity (%) | Fatalities / 100k Pop | Policy Severity Tier |
|:---:|:---|:---:|:---:|:---:|:---:|:---:|
| **1** | **Mizoram** | 73 | 61 | **83.56%** | 4.92 | Critical Alert |
| **2** | **Bihar** | 10,801 | 8,898 | **82.38%** | 7.13 | Critical Alert |
| **3** | **Punjab** | 6,128 | 4,688 | **76.50%** | 15.55 | Critical Alert |
| **4** | **Jharkhand** | 5,175 | 3,898 | **75.32%** | 10.10 | Critical Alert |
| **5** | **Uttarakhand** | 1,674 | 1,042 | **62.25%** | 9.26 | High Alert |
| **6** | **Meghalaya** | 229 | 134 | **58.52%** | 3.98 | High Alert |
| **7** | **DNH & Daman & Diu** | 173 | 98 | **56.65%** | 8.47 | High Alert |
| **8** | **Uttar Pradesh** | 41,746 | 22,595 | **54.12%** | 9.76 | High Alert |
| **9** | **Gujarat** | 15,751 | 7,618 | **48.37%** | 10.82 | Moderate Alert |
| **10** | **Rajasthan** | 23,614 | 11,104 | **47.02%** | 13.70 | Moderate Alert |
| **11** | **Haryana** | 10,531 | 4,922 | **46.74%** | 17.45 | Moderate Alert |
| **12** | **West Bengal** | 13,350 | 5,770 | **43.22%** | 5.82 | Moderate Alert |
| **13** | **Chhattisgarh** | 13,264 | 5,824 | **43.91%** | 19.79 | Moderate Alert |
| **14** | **Assam** | 7,023 | 2,994 | **42.63%** | 8.41 | Moderate Alert |
| **15** | **Tripura** | 520 | 218 | **41.92%** | 5.23 | Moderate Alert |
| ... | *36-Entity CSV Sum (2022)* | *460,639* | *164,494* | ***35.71%*** | *11.99* | *CSV Baseline* |
| ... | *MoRTH PDF Headline (2022)* | *461,312* | *168,491* | ***36.52%*** | *12.28* | *Published Ref.* |
| **34** | **Tamil Nadu** | 64,105 | 14,504 | **22.63%** | 18.96 | High Reporting |
| **36** | **Kerala** | 43,910 | 4,317 | **9.83%** | 12.09 | High Reporting |

---

### B. The Volume vs. Severity Paradox Explained

```
The Accident Reporting Paradox: High Volume vs High Lethality
┌────────────────────┬─────────────────┬─────────────────┬────────────────────┬────────────────────┐
│ State              │ Total Accidents │ Persons Killed  │ Fatality Severity  │ Accidents/100k Pop │
├────────────────────┼─────────────────┼─────────────────┼────────────────────┼────────────────────┤
│ Tamil Nadu         │ 64,105 (#1)     │ 14,504          │ 22.63% (Low)       │ 83.82 (High FIR)   │
│ Kerala             │ 43,910 (#3)     │  4,317          │  9.83% (Lowest)    │ 123.00 (High FIR)  │
│ Bihar              │ 10,801 (#13)    │  8,898          │ 82.38% (Extreme)   │  8.65 (Low FIR)    │
│ Punjab             │  6,128 (#18)    │  4,688          │ 76.50% (Extreme)   │ 20.33 (Low FIR)    │
│ Uttar Pradesh      │ 41,746 (#4)     │ 22,595 (#1)     │ 54.12% (Extreme)   │ 18.03 (Moderate)   │
└────────────────────┴─────────────────┴─────────────────┴────────────────────┴────────────────────┘
```

1. **Why Raw Accident Counts Mislead**:
   - **Tamil Nadu** and **Kerala** record high accident numbers primarily due to institutional reporting efficiency: digitized police FIR systems, mandatory reporting of minor non-injury vehicle scratches, and prompt claims documentation.
   - Conversely, in **Bihar**, **Punjab**, and **Jharkhand**, minor fender-benders and property-damage crashes are resolved informally without police intervention. An accident typically only enters police records if an individual is killed or critically injured.
2. **The Trauma and Golden Hour Deficit**:
   - On highways across Bihar, Uttar Pradesh, and Punjab, high commercial vehicle speeds combined with inadequate tertiary trauma centers and emergency ambulance response times result in catastrophic lethality when crashes occur.

---

## 5. Scenario Budget Allocation Model

Modeled in [`dashboard/indian_road_accidents_analysis.xlsx`](file:///c:/Users/ratan/OneDrive/Desktop/DA%20projects/project2_road_accidents_india/dashboard/indian_road_accidents_analysis.xlsx) on sheet **`Scenario_Model`**:

### Policy Hypothesis:
A federal road safety intervention fund of **₹1,000 Crore** is allocated proportionally across the top 5 deadliest major states (Bihar, Punjab, Jharkhand, Uttarakhand, Uttar Pradesh) targeting highway speed management, black spot engineering, and trauma response to **reduce fatality severity by 10%**.

```
Budget Allocation & Lives Saved Model (Top 5 Deadliest States):
┌───┬────────────────┬───────────────────┬─────────────────────┬───────────────────┬────────────────────┬────────────────────────┐
│ # │ State          │ Baseline Acc (22) │ Baseline Fatal (22) │ Target Fatalities │ Lives Saved / Year │ Allocated Budget (₹Cr) │
├───┼────────────────┼───────────────────┼─────────────────────┼───────────────────┼────────────────────┼────────────────────────┤
│ 1 │ Bihar          │ 10,801            │  8,898              │  8,008            │   890 lives        │ ₹216.39 Cr             │
│ 2 │ Punjab         │  6,128            │  4,688              │  4,219            │   469 lives        │ ₹114.01 Cr             │
│ 3 │ Jharkhand      │  5,175            │  3,898              │  3,508            │   390 lives        │ ₹94.79 Cr              │
│ 4 │ Uttarakhand    │  1,674            │  1,042              │    938            │   104 lives        │ ₹25.34 Cr              │
│ 5 │ Uttar Pradesh  │ 41,746            │ 22,595              │ 20,336            │ 2,259 lives        │ ₹549.48 Cr             │
├───┴────────────────┼───────────────────┼─────────────────────┼───────────────────┼────────────────────┼────────────────────────┤
│ TOTALS             │ 65,524            │ 41,121              │ 37,009            │ 4,112 lives saved  │ ₹1,000.01 Cr*          │
└────────────────────┴───────────────────┴─────────────────────┴───────────────────┴────────────────────┴────────────────────────┘
Cost-Effectiveness: ₹24.32 Lakhs per life saved (*individual rounded 2-dp state allocations sum to ₹1,000.01 Cr).
```

### Advanced Excel Formulas Implemented:
* **`LET` Function**: Used in calculating annual lives saved:
  ```excel
  =_xlfn.LET(base_fat, F13, scen_fat, I13, base_fat - scen_fat)
  ```
* **`XLOOKUP` Function**: Powers dynamic state benchmarking in `Summary_Dashboard`:
  ```excel
  =_xlfn.XLOOKUP(C11, Clean_Data!A2:A181, Clean_Data!G2:G181)
  ```
* **`FILTER` Function**: Dynamically extracts high-severity states:
  ```excel
  =_xlfn.FILTER(Clean_Data!A2:H181, (Clean_Data!B2:B181=2022)*(Clean_Data!F2:F181>=50))
  ```

---

## 6. Critical Limitations of Indian Government Data

1. **FIR-Centric Reporting Bias**: MoRTH datasets derive entirely from police First Information Reports (FIRs) under Section 279/304A IPC. Crashes that do not trigger an FIR are absent from official statistics, heavily distorting inter-state comparisons.
2. **Post-Crash Mortality Omission**: Hospitalized victims who succumb to injuries 7 to 30 days after a crash are frequently omitted because police records are not dynamically linked with hospital mortuary logs.
3. **Under-Reporting of Vulnerable Road Users**: Pedestrians, cyclists, and two-wheeler riders in rural and peri-urban stretches frequently experience unrecorded hit-and-run collisions.
4. **Administrative Restructuring Gaps**: Boundary changes (e.g. Telangana 2014, J&K/Ladakh 2019, DNH/DD 2020) create discontinuous baseline comparisons unless explicitly normalized via transformation mapping.
5. **No Speed / Telemetry Capture**: Official tables do not log vehicular speed telemetry, road super-elevation gradients, or collision impact angles, preventing purely mechanical causal modeling.

---

## 7. Repository Structure

```
project2_road_accidents_india/
├── data/                                # Raw and processed data
│   ├── clean_road_accidents_india.csv   # Normalized master dataset (2018-2022)
│   ├── raw_state_population.csv         # MoHFW Census population projections
│   ├── state_name_mapping.csv           # Anomaly and spelling dictionary
│   └── raw_morth_annual_reports/        # Raw multi-year annual report CSVs
│       ├── morth_road_accidents_2018.csv
│       ├── morth_road_accidents_2019.csv
│       ├── morth_road_accidents_2020.csv
│       ├── morth_road_accidents_2021.csv
│       └── morth_road_accidents_2022.csv
├── dashboard/                           # Excel models & Power Query specifications
│   ├── indian_road_accidents_analysis.xlsx  # Dynamic Array Workbook with Scenario Sheet
│   ├── power_query_steps.md             # Complete M code folder-append pipeline
│   └── clean_road_accidents_india.csv   # Dashboard data asset
├── scripts/                             # Automation scripts
│   ├── collect_data.py                  # Generates raw annual reports & population
│   ├── clean_data.py                    # Pandas normalization & ranking engine
│   └── build_advanced_excel.py          # openpyxl workbook generator (LET, FILTER, XLOOKUP)
├── docs/                                # Documentation & analysis
│   └── README.md                        # Complete project report
├── notebooks/                           # Exploratory workspace
└── README.md                            # Project overview
```

---

## 8. Reproducibility Guide

```bash
# 1. Generate raw multi-year reports and population reference tables
python project2_road_accidents_india/scripts/collect_data.py

# 2. Run data cleaning, state name normalization, and per-capita calculations
python project2_road_accidents_india/scripts/clean_data.py

# 3. Build the advanced Excel workbook with dynamic array formulas and scenario model
python project2_road_accidents_india/scripts/build_advanced_excel.py
```

