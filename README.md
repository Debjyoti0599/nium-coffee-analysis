# ACME Baristas — Global Coffee Market Analysis
** Data Analytics Case Study**

---

## Business Recommendation

**Recommended markets for ACME Baristas: Brazil, Philippines, Indonesia**

These three markets were selected based on sustained high domestic coffee consumption 
(2015–2025), large population bases, and strong growth trajectories — all critical 
factors for a new coffee chain entry.

---

## Project Structure

Market-coffee-analysis/

├── pipeline.py              # Full data pipeline: ingest, clean, join, load

├── config.py                # Database credentials (excluded from repo)

├── dashboard/

│   └── app.py               # Streamlit dashboard

├── sql/

│   ├── 01_top_markets.sql   # Avg consumption ranking by country

│   ├── 02_consumption_trend.sql  # YoY growth trends for top 10 markets

│   └── 03_per_capita.sql    # Per capita consumption analysis

├── data/                    # Raw datasets (excluded from repo)

└── README.md

---

## How to Run

### 1. Clone the repository
```bash
git clone https://github.com/Debjyoti0599/Market-coffee-analysis.git
cd Market-coffee-analysis
```

### 2. Install dependencies
```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install pandas psycopg2-binary sqlalchemy streamlit plotly openpyxl requests
```

### 3. Configure database
Create a `config.py` file in the root directory:
```python
DB_URL = "postgresql://username:password@host/dbname"
```

### 4. Download raw datasets
- Coffee data: https://apps.fas.usda.gov/psdonline/app/index.html#/app/downloads
- Population data: https://data.worldbank.org/indicator/SP.POP.TOTL
- Country codes: https://public.opendatasoft.com/explore/dataset/countries-codes/table/

Place all CSVs in the `data/` folder.

### 5. Run the pipeline
```bash
python pipeline.py
```

### 6. Launch the dashboard
```bash
cd dashboard
streamlit run app.py
```

### 7. PostgreSQL connection
A read-only connection string for the hosted Neon instance is available on request.
# config.py
DB_URL = "postgresql://readonly_user:ReadOnly@ep-super-bar-atvsz5nn.c-9.us-east-1.aws.neon.tech/neondb?sslmode=require"
---

## Reflection

### Key Design Choices

**Two-pass country code join:** The USDA coffee dataset uses non-standard 2-letter 
country codes that don't fully match ISO2 standards. I implemented a two-pass join 
strategy — first attempting an ISO2 code match, then falling back to country name 
matching for unresolved rows. This recovered approximately 66 additional country matches 
that would have been lost with a single-pass join.

**Attribute filtering:** The USDA dataset contains 19 distinct attributes per country 
per year (production, exports, imports, stocks, etc.). I filtered specifically for 
Domestic Consumption and Roast & Ground Consumption — the metrics most relevant to 
a café chain's market entry decision.

**Wide-to-long transformation:** The World Bank population data is distributed in wide 
format with one column per year (1960–2025). I used pandas `melt()` to unpivot it into 
long format before joining, enabling a clean year-level join with the coffee data.

**Per-capita normalization:** Raw consumption volume favors large countries. I computed 
kg per person per year to distinguish between high-volume markets (large population, 
moderate habit) and high-intensity markets (strong coffee culture regardless of size). 
This gives ACME a more nuanced market entry signal.

### Challenges and How I Overcame Them

**Country code mismatches:** Three datasets used different country identification 
systems. Resolved through the country codes bridge table (ISO2 ↔ ISO3 ↔ name) and 
the two-pass join strategy described above.

**Type mismatch in year join:** The population year column retained float type after 
melt (2015.0 vs 2015), causing silent join failures where rows simply didn't match 
without throwing an error. Resolved by explicitly casting both year columns to integer 
before joining.

**BOM encoding artifact:** The country codes CSV was saved in UTF-8-with-BOM format, 
producing garbled characters in the first column name. Resolved with a targeted 
string replace on column headers.

### Assumptions Made

- USDA Market Year is treated as equivalent to calendar year for population join purposes
- Countries with no ISO match after two-pass join (approx. 5 countries including 
  Kosovo and Taiwan) were excluded — these have disputed or non-standard ISO status
- The European Union aggregate row in the coffee data was excluded as it has no 
  corresponding population entry at country level
- Coffee consumption values are taken as reported — no outlier correction applied
- Analysis focuses on 2015–2025 to reflect current market conditions rather than 
  historical trends

### What I Would Do Differently With More Time

- Build a manual country code mapping table to recover the remaining unmatched countries
- Incorporate GDP per capita and urbanization data to strengthen market entry scoring
- Add a composite Market Attractiveness Score combining consumption, growth rate, 
  population, and economic indicators into a single ranked index
- Deploy the Streamlit dashboard to Streamlit Cloud for a live hosted link
- Add data freshness checks and logging to the pipeline for production readiness

### What Additional Data Would Strengthen the Insights

- **GDP per capita** — purchasing power directly affects café spend per visit
- **Urbanization rate** — café chains thrive in urban environments
- **Existing café chain density** — market saturation indicator
- **Coffee import prices** — input cost risk for ACME's supply chain
- **Consumer sentiment data** — brand perception and willingness to pay

---

## Data Sources

| Dataset | Source | Format |
|---------|--------|--------|
| Coffee consumption | USDA PSD Online | CSV |
| World population | World Bank Open Data | CSV (wide format) |
| Country codes | OpenDataSoft | CSV (semicolon-delimited) |

