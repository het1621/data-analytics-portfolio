"""
Script: clean_data.py
Purpose: Clean, standardize state names, unpivot/merge multi-year MoRTH files,
         merge with population, calculate per-capita and severity rates using Pandas.
"""

import os
import glob
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
DASHBOARD_DIR = os.path.join(BASE_DIR, 'dashboard')
os.makedirs(DASHBOARD_DIR, exist_ok=True)

RAW_REPORTS_DIR = os.path.join(DATA_DIR, 'raw_morth_annual_reports')
POPULATION_FILE = os.path.join(DATA_DIR, 'raw_state_population.csv')
MAPPING_FILE = os.path.join(DATA_DIR, 'state_name_mapping.csv')

print("1. Loading raw multi-year reports and reference mappings...")

# Load state name mapping dictionary
mapping_df = pd.read_csv(MAPPING_FILE)
# Create lookup dictionary: raw_name.lower().strip() -> standard_name
state_map = dict(zip(mapping_df['Raw_Input_Name'].str.strip(), mapping_df['Standard_State_Name'].str.strip()))

# Load population data
pop_df = pd.read_csv(POPULATION_FILE)
pop_df['State_UT'] = pop_df['State_UT'].str.strip()

# Ingest all multi-year annual report CSVs
all_files = glob.glob(os.path.join(RAW_REPORTS_DIR, 'morth_road_accidents_*.csv'))
print(f"Found {len(all_files)} annual report files: {[os.path.basename(f) for f in all_files]}")

dfs = []
for f in sorted(all_files):
    df_temp = pd.read_csv(f)
    dfs.append(df_temp)

combined_raw = pd.concat(dfs, ignore_index=True)
print(f"Combined raw row count: {len(combined_raw)} rows across {combined_raw['Reporting_Year'].nunique()} years.")

print("\n2. Standardizing state names & resolving political / administrative anomalies...")
# Trim whitespace
combined_raw['Raw_State_Clean'] = combined_raw['State_UT'].astype(str).str.strip()

# Apply mapping dictionary
combined_raw['Standard_State'] = combined_raw['Raw_State_Clean'].map(state_map).fillna(combined_raw['Raw_State_Clean'])

# Group by Standard_State and Reporting_Year to combine any historical split fragments (e.g. DNH + DD before 2020)
aggregated = combined_raw.groupby(['Standard_State', 'Reporting_Year'], as_index=False).agg({
    'Total_Accidents': 'sum',
    'Persons_Killed': 'sum',
    'Persons_Injured': 'sum'
}).rename(columns={'Standard_State': 'State_UT', 'Reporting_Year': 'Year'})

print("\n3. Merging with state population data...")
merged = pd.merge(aggregated, pop_df, on='State_UT', how='left')

# Check for any missing population mappings
missing_pop = merged[merged['Projected_Population_2021'].isna()]['State_UT'].unique()
if len(missing_pop) > 0:
    print(f"WARNING: Missing population data for: {missing_pop}")
else:
    print("All 36 States and UTs successfully matched to population figures!")

print("\n4. Calculating Fatality Severity & Per-Capita Rates...")
# Fatality Severity = (Persons Killed / Total Accidents) * 100 (deaths per 100 accidents)
merged['Fatality_Severity_Rate'] = np.where(
    merged['Total_Accidents'] > 0,
    np.round((merged['Persons_Killed'] / merged['Total_Accidents']) * 100, 2),
    0.0
)

# Accident Rate per 100,000 Population
merged['Accidents_Per_100k_Pop'] = np.round(
    (merged['Total_Accidents'] / merged['Projected_Population_2021']) * 100000, 2
)

# Fatality Rate per 100,000 Population (Mortality Risk)
merged['Fatalities_Per_100k_Pop'] = np.round(
    (merged['Persons_Killed'] / merged['Projected_Population_2021']) * 100000, 2
)

# Injury Rate per 100,000 Population
merged['Injuries_Per_100k_Pop'] = np.round(
    (merged['Persons_Injured'] / merged['Projected_Population_2021']) * 100000, 2
)

# Categorize State vs UT
ut_list = [
    "Andaman and Nicobar Islands", "Chandigarh", "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi", "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry"
]
merged['Entity_Type'] = np.where(merged['State_UT'].isin(ut_list), 'Union Territory', 'State')

# Sort chronologically and by severity
merged = merged.sort_values(by=['Year', 'Fatality_Severity_Rate'], ascending=[True, False]).reset_index(drop=True)

# Export clean master dataset
clean_csv_path1 = os.path.join(DATA_DIR, 'clean_road_accidents_india.csv')
clean_csv_path2 = os.path.join(DASHBOARD_DIR, 'clean_road_accidents_india.csv')
merged.to_csv(clean_csv_path1, index=False)
merged.to_csv(clean_csv_path2, index=False)
print(f"Clean master dataset exported to:\n - {clean_csv_path1}\n - {clean_csv_path2}")

print("\n" + "="*80)
print("5. STATE SEVERITY & PER-CAPITA RANKINGS (LATEST REPORTING YEAR: 2022)")
print("="*80)
df_2022 = merged[merged['Year'] == 2022].copy()
df_2022['Severity_Rank'] = df_2022['Fatality_Severity_Rate'].rank(ascending=False, method='min').astype(int)
df_2022['Per_Capita_Fatal_Rank'] = df_2022['Fatalities_Per_100k_Pop'].rank(ascending=False, method='min').astype(int)
df_2022['Volume_Accidents_Rank'] = df_2022['Total_Accidents'].rank(ascending=False, method='min').astype(int)

top_severity = df_2022.sort_values(by='Fatality_Severity_Rate', ascending=False)
print(f"{'Rank':<4} | {'State / UT':<35} | {'Accidents':<10} | {'Fatalities':<10} | {'Severity (D/100A)':<18} | {'Fat/100k Pop':<12}")
print("-" * 98)
for _, r in top_severity.head(10).iterrows():
    print(f"{r['Severity_Rank']:<4} | {r['State_UT']:<35} | {r['Total_Accidents']:<10,d} | {r['Persons_Killed']:<10,d} | {r['Fatality_Severity_Rate']:<18.2f} | {r['Fatalities_Per_100k_Pop']:<12.2f}")

print("\n" + "="*80)
print("6. THE VOLUME VS SEVERITY PARADOX (TAMIL NADU VS BIHAR & PUNJAB)")
print("="*80)
paradox_states = df_2022[df_2022['State_UT'].isin(['Tamil Nadu', 'Bihar', 'Punjab', 'Uttar Pradesh', 'Kerala'])]
print(paradox_states[['State_UT', 'Total_Accidents', 'Persons_Killed', 'Fatality_Severity_Rate', 'Accidents_Per_100k_Pop', 'Fatalities_Per_100k_Pop']].to_string(index=False))

print("\nData cleaning & transformation pipeline successfully completed!")

