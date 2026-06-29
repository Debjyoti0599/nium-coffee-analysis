# dashboard/app.py

import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_URL

engine = create_engine(DB_URL)

# ── Page Config ────────────────────────────────────────────
st.set_page_config(
    page_title="ACME Baristas — Global Market Analysis",
    page_icon="☕",
    layout="wide"
)

st.title("☕ ACME Baristas — Global Coffee Market Analysis")
st.markdown("*Powered by USDA PSD Coffee Data, World Bank Population Data, and OpenDataSoft Country Codes*")
st.divider()

# ── Load Data from PostgreSQL ──────────────────────────────
@st.cache_data
def load_data():
    top_markets = pd.read_sql("SELECT * FROM top_markets", engine)
    trend       = pd.read_sql("SELECT * FROM consumption_trend", engine)
    per_capita  = pd.read_sql("SELECT * FROM per_capita_consumption", engine)
    return top_markets, trend, per_capita

top_markets, trend, per_capita = load_data()

# ── BUSINESS QUESTION 1 ────────────────────────────────────
st.header("🌍 Q1: Which 3 markets should ACME Baristas enter?")

col1, col2 = st.columns([2, 1])

with col1:
    top20 = top_markets.head(20)
    fig1 = px.bar(
        top20,
        x="avg_consumption",
        y="country_name",
        orientation="h",
        title="Top 20 Markets by Average Domestic Coffee Consumption (2015–2025)",
        labels={"avg_consumption": "Avg Consumption (1000 x 60kg bags)",
                "country_name": "Country"},
        color="avg_consumption",
        color_continuous_scale="Oranges"
    )
    fig1.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader("📊 Top 10 Markets")
    st.dataframe(
        top_markets[["country_name", "avg_consumption",
                     "consumption_per_million_people"]].head(10),
        use_container_width=True
    )

# Recommendation box
top3 = top_markets.head(3)["country_name"].tolist()
st.success(f"""
**Recommended Markets: {top3[0]}, {top3[1]}, {top3[2]}**

These markets show the highest sustained coffee consumption over 2015–2025,
indicating established coffee culture, consumer demand, and market size —
all critical factors for a new coffee chain entry.
""")

st.divider()

# ── BUSINESS QUESTION 2 ────────────────────────────────────
st.header("📈 Q2: Is this a good time to enter the coffee market?")

fig2 = px.line(
    trend,
    x="market_year",
    y="consumption",
    color="country_name",
    title="Coffee Consumption Trend — Top 10 Markets (2015–2025)",
    labels={"market_year": "Year",
            "consumption": "Consumption (1000 x 60kg bags)",
            "country_name": "Country"},
    markers=True
)
st.plotly_chart(fig2, use_container_width=True)

# YoY growth heatmap
pivot = trend.groupby(["country_name", "market_year"])["yoy_growth_pct"].mean().unstack()

fig3 = px.imshow(
    pivot,
    title="Year-on-Year Growth % Heatmap — Top 10 Markets",
    labels={"x": "Year", "y": "Country", "color": "YoY Growth %"},
    color_continuous_scale="RdYlGn",
    aspect="auto"
)
st.plotly_chart(fig3, use_container_width=True)

# Market timing insight
avg_growth = trend["yoy_growth_pct"].mean()
if avg_growth > 0:
    st.success(f"✅ **Yes — the market is growing.** Average YoY growth across top 10 markets: **{avg_growth:.1f}%**")
else:
    st.warning(f"⚠️ **Caution — average growth is flat/negative:** {avg_growth:.1f}% YoY across top 10 markets")

st.divider()

# ── BUSINESS QUESTION 3 ────────────────────────────────────
st.header("🎯 Q3: Opportunities and Risks for ACME Baristas")

col3, col4 = st.columns(2)

with col3:
    # Per capita — latest year
    latest_year = per_capita["market_year"].max()
    per_capita_latest = per_capita[per_capita["market_year"] == latest_year].head(20)

    fig4 = px.bar(
        per_capita_latest,
        x="kg_per_person_per_year",
        y="country_name",
        orientation="h",
        title=f"Per Capita Coffee Consumption ({latest_year})",
        labels={"kg_per_person_per_year": "kg per person per year",
                "country_name": "Country"},
        color="kg_per_person_per_year",
        color_continuous_scale="Blues"
    )
    fig4.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig4, use_container_width=True)

with col4:
    # Bubble chart: population vs consumption
    latest_markets = top_markets.copy()
    fig5 = px.scatter(
        latest_markets,
        x="avg_population",
        y="avg_consumption",
        size="avg_consumption",
        color="consumption_per_million_people",
        hover_name="country_name",
        title="Population vs Consumption — Opportunity Matrix",
        labels={"avg_population": "Avg Population",
                "avg_consumption": "Avg Consumption",
                "consumption_per_million_people": "Consumption per Million People"},
        color_continuous_scale="Viridis"
    )
    st.plotly_chart(fig5, use_container_width=True)

st.subheader("Key Insights")
col5, col6 = st.columns(2)

with col5:
    st.info("""
    **🟢 Opportunities**
    - Large populations with low per-capita consumption = untapped growth potential
    - Markets showing consistent YoY growth signal rising coffee culture
    - Roast & Ground segment growing faster than instant in emerging markets
    """)

with col6:
    st.error("""
    **🔴 Risks**
    - High per-capita markets may be saturated with existing chains
    - Economic volatility in emerging markets affects discretionary spending
    - Regional competition from local café culture in established markets
    """)

st.divider()
st.caption("Data sources: USDA PSD Coffee Database | World Bank Population Indicators | OpenDataSoft Country Codes")