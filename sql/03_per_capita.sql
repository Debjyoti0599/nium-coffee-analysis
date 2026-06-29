-- 03_per_capita.sql
-- Purpose: Per capita consumption to find high-consumption cultures
-- vs high population opportunity markets
-- Used to answer: Opportunities and risks for ACME

CREATE TABLE IF NOT EXISTS per_capita_consumption AS

SELECT
    iso3,
    country_name,
    market_year,
    value_1000_bags                                AS total_consumption,
    population,
    ROUND(
        (value_1000_bags * 1000 * 60 / population)::NUMERIC, 4
    )                                              AS kg_per_person_per_year
FROM coffee_market
WHERE attribute = 'Domestic Consumption'
ORDER BY market_year DESC, kg_per_person_per_year DESC;