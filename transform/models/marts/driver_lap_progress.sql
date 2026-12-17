-- Each driver's clock at the end of a lap. A missing split invalidates the
-- cumulative time from that point forward, even when later splits are present.
WITH stops AS (
    SELECT season, round, driver_id, lap, COUNT(*) AS stop_count
    FROM {{ ref('fct_pit_stops') }}
    GROUP BY season, round, driver_id, lap
)
SELECT
    l.season, l.round, l.driver_id, l.lap, l.position, l.lap_time_s,
    COALESCE(s.stop_count, 0) AS stop_count,
    CASE WHEN COUNT(l.lap_time_s) OVER progress = l.lap
         THEN ROUND(SUM(l.lap_time_s) OVER progress, 3)
    END AS elapsed_s
FROM {{ ref('fct_lap_times') }} AS l
LEFT JOIN stops AS s USING (season, round, driver_id, lap)
WINDOW progress AS (
    PARTITION BY l.season, l.round, l.driver_id
    ORDER BY l.lap ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
)
