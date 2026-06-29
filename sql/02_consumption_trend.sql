-- 02_consumption_trend.sql
CREATE TABLE IF NOT EXISTS consumption_trend AS
WITH top10 AS (
    SELECT country_name
    FROM coffee_market
    WHERE attribute = 'Domestic Consumption'
    GROUP BY country_name
    ORDER BY AVG(value_1000_bags) DESC
    LIMIT 10
)
SELECT
    cm.country_name,
    cm.market_year,
    cm.value_1000_bags                                          AS consumption,
    cm.value_1000_bags - LAG(cm.value_1000_bags)
        OVER (
            PARTITION BY cm.country_name
            ORDER BY cm.market_year
        )                                                       AS yoy_change,
    ROUND(
        (
            (cm.value_1000_bags - LAG(cm.value_1000_bags)
                OVER (
                    PARTITION BY cm.country_name
                    ORDER BY cm.market_year
                )
            )::NUMERIC
            / NULLIF(LAG(cm.value_1000_bags)
                OVER (
                    PARTITION BY cm.country_name
                    ORDER BY cm.market_year
                ), 0)::NUMERIC * 100
        )
    , 2)                                                        AS yoy_growth_pct
FROM coffee_market cm
WHERE cm.attribute = 'Domestic Consumption'
  AND cm.country_name IN (SELECT country_name FROM top10)
ORDER BY cm.country_name, cm.market_year;