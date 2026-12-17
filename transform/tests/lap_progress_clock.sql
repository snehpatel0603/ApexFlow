-- Check clock increments independently of the running sum in the model.
WITH splits AS (
    SELECT *, LAG(elapsed_s) OVER (
        PARTITION BY season, round, driver_id ORDER BY lap
    ) AS previous_s
    FROM {{ ref('driver_lap_progress') }}
)
SELECT * FROM splits
WHERE elapsed_s IS NULL OR lap_time_s <= 0
   OR ABS(elapsed_s - COALESCE(previous_s, 0) - lap_time_s) > 0.0005
