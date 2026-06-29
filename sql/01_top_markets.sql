-- 01_top_markets.sql
-- Purpose: Rank countries by average domestic consumption (2015-2025)
-- Unit: 1000 x 60kg bags (USDA standard unit)
-- Used to answer: Which 3 markets should ACME Baristas enter?

CREATE TABLE IF NOT EXISTS top_markets AS

SELECT
    iso3,
    country_name,
    ROUND(AVG(value_1000_bags)::NUMERIC, 2)        AS avg_consumption,
    ROUND(MAX(value_1000_bags)::NUMERIC, 2)        AS peak_consumption,
    ROUND(MIN(value_1000_bags)::NUMERIC, 2)        AS min_consumption,
    ROUND(AVG(population)::NUMERIC, 0)             AS avg_population,
    ROUND(
        (AVG(value_1000_bags) / AVG(population) * 1000000)::NUMERIC, 4
    )                                              AS consumption_per_million_people,
    COUNT(DISTINCT market_year)                    AS years_of_data
FROM coffee_market
WHERE attribute = 'Domestic Consumption'
GROUP BY iso3, country_name
ORDER BY avg_consumption DESC;