##Imports and Config

import pandas as pd
from sqlalchemy import create_engine
from config import DB_URL

# Create database connection engine
engine = create_engine(DB_URL)
print("Database connection ready")

##Loading Data

# ── BLOCK 2: Load Coffee Data ──────────────────────────────

coffee_raw = pd.read_csv("data/psd_coffee.csv", encoding="latin-1")

print("Coffee shape:", coffee_raw.shape)
print("Sample Country_Codes:", coffee_raw["Country_Code"].unique()[:10])
print("Sample Attributes:", coffee_raw["Attribute_Description"].unique()[:5])

# ── BLOCK 3: Load Population Data ──────────────────────────

pop_raw = pd.read_csv("data/API_SP.POP.TOTL_DS2_en_csv_v2_451027.csv",
                       skiprows=4,
                       encoding="latin-1")

print("\nPopulation shape:", pop_raw.shape)
print("Population columns (first 8):", pop_raw.columns.tolist()[:8])

# ── BLOCK 4: Load Country Codes ────────────────────────────

country_raw = pd.read_csv("data/countries-codes.csv",
                           sep=";",
                           encoding="latin-1")

print("\nCountry codes shape:", country_raw.shape)
print("Country codes columns:", country_raw.columns.tolist())

# ── BLOCK 5: Clean & Join All Three Datasets ───────────────

# --- 5a: Clean Coffee Data ---
attributes_needed = ["Domestic Consumption", "Rst,Ground Dom. Consum"]

coffee = coffee_raw[
    coffee_raw["Attribute_Description"].isin(attributes_needed)
].copy()

coffee = coffee[["Country_Code", "Country_Name", "Market_Year",
                 "Attribute_Description", "Value"]]

# Filter BEFORE type conversion
coffee = coffee[coffee["Market_Year"] >= 2015].copy()

# Now convert to Int64 for join compatibility
coffee["Market_Year"] = coffee["Market_Year"].astype(int)

print("Coffee filtered shape:", coffee.shape)
print("Years covered:", sorted(coffee["Market_Year"].unique()))

# --- 5b: Clean Country Codes ---
# Fix the BOM character in first column name
country_raw.columns = country_raw.columns.str.replace("ï»¿", "", regex=False)

# Keep only columns we need for joining
country = country_raw[["ISO2 CODE", "ISO3 CODE", "LABEL EN"]].copy()

# Rename for clarity
country.columns = ["iso2", "iso3", "country_name_clean"]

# Drop rows where either ISO code is missing
country = country.dropna(subset=["iso2", "iso3"])

print("\nCountry codes clean shape:", country.shape)
print("Sample:\n", country.head(3))

# --- 5c: Clean Population Data ---
# Drop columns we don't need
pop = pop_raw.drop(columns=["Indicator Name", "Indicator Code"], errors="ignore")

# Rename for clarity
pop = pop.rename(columns={"Country Name": "country_name", 
                           "Country Code": "iso3"})

# Unpivot from wide to long format
# Before: one row per country, one column per year (1960, 1961 ... 2025)
# After:  one row per country per year
pop = pop.melt(id_vars=["country_name", "iso3"],
               var_name="year",
               value_name="population")

# Convert year to integer and filter recent years only
pop["year"] = pd.to_numeric(pop["year"], errors="coerce")
pop = pop[pop["year"] >= 2015]
pop["year"] = pop["year"].astype(int)
pop = pop.dropna(subset=["population"])

print("\nPopulation clean shape:", pop.shape)
print("Sample:\n", pop.head(3))

# ── BLOCK 5d: Fix Join Logic ───────────────────────────────

# Diagnose the mismatch first
print("Coffee ISO2 sample:", coffee["Country_Code"].unique()[:10])
print("Country table ISO2 sample:", country["iso2"].unique()[:10])

# The issue: USDA uses its own non-standard 2-letter codes
# e.g. 'BR' for Brazil works, but many others don't match ISO2
# Solution: join on country NAME instead of code as fallback

# First attempt: join on ISO2 code (works for some)
coffee_joined = coffee.merge(
    country,
    left_on="Country_Code",
    right_on="iso2",
    how="left"
)       

# For rows where ISO3 is still null after first join,
# try joining on country name as fallback
unmatched_mask = coffee_joined["iso3"].isna()
print(f"\nUnmatched after ISO2 join: {unmatched_mask.sum()} rows")

# Fix: for unmatched rows, try matching USDA country name 
# to country_name_clean in country table
coffee_unmatched = coffee[unmatched_mask.values].copy()
coffee_unmatched = coffee_unmatched.merge(
    country,
    left_on="Country_Name",
    right_on="country_name_clean",
    how="left"
)

# Combine matched and fallback-matched
coffee_matched = coffee_joined[~unmatched_mask].copy()
coffee_full = pd.concat([coffee_matched, coffee_unmatched], ignore_index=True)

print(f"After name fallback - still unmatched: {coffee_full['iso3'].isna().sum()} rows")

# ── BLOCK 6: Final Clean + Load to PostgreSQL ──────────────

# Join population using iso3 + year
pop_join = pop[["iso3", "year", "population"]].copy()
pop_join["year"] = pop_join["year"].astype(int)

final = coffee_full.merge(
    pop_join,
    left_on=["iso3", "Market_Year"],
    right_on=["iso3", "year"],
    how="left"
)

# Report unmatched
still_null = final[final["population"].isna()]["Country_Name"].unique()
print(f"\nCountries with no population match ({len(still_null)}):", still_null[:10])

# Drop unmatched rows
final_clean = final.dropna(subset=["population", "iso3"]).copy()

# Fix duplicate iso2 columns — drop the one from country table, keep USDA one
# Rename USDA code first, then drop duplicate
final_clean = final_clean.rename(columns={"Country_Code": "iso2_usda"})

# Drop any column named 'iso2' from the country merge
cols_to_drop = [c for c in final_clean.columns if c == "iso2"]
final_clean = final_clean.drop(columns=cols_to_drop, errors="ignore")
final_clean = final_clean.drop(columns=["year"], errors="ignore")

# Rename remaining columns cleanly
final_clean = final_clean.rename(columns={
    "iso2_usda":              "iso2_usda",
    "Country_Name":           "country_name_usda",
    "Market_Year":            "market_year",
    "Attribute_Description":  "attribute",
    "Value":                  "value_1000_bags",
    "country_name_clean":     "country_name",
})

# Final column selection
keep_cols = ["iso2_usda", "iso3", "country_name", "country_name_usda",
             "market_year", "attribute", "value_1000_bags", "population"]
final_clean = final_clean[keep_cols]

print("\nFinal clean shape:", final_clean.shape)
print("Sample:\n", final_clean.head(3))

# Load to PostgreSQL
final_clean.to_sql(
    name="coffee_market",
    con=engine,
    if_exists="replace",
    index=False
)

# ── PHASE 4: Run SQL Transformation Files ──────────────────
from sqlalchemy import text

sql_files = ["sql/01_top_markets.sql",
             "sql/02_consumption_trend.sql",
             "sql/03_per_capita.sql"]

with engine.connect() as conn:
    for filepath in sql_files:
        table_name = filepath.split("/")[1].replace(".sql","").split("_",1)[1]
        conn.execute(text(f"DROP TABLE IF EXISTS {table_name}"))
        
        with open(filepath, "r") as f:
            sql = f.read()
        try:
            conn.execute(text(sql))
            conn.commit()
            print(f"✓ {filepath} executed successfully")
        except Exception as e:
            print(f"✗ Error in {filepath}: {e}")
            conn.rollback()

print("\nAll SQL transformations complete")
