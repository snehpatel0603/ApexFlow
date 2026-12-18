-- Bahrain 2024, lap 57. Check the gap when the race is in the warehouse.
WITH comparison AS (
    SELECT
        MAX(elapsed_s) FILTER (WHERE driver_id = 'hamilton') AS ham,
        MAX(elapsed_s) FILTER (WHERE driver_id = 'max_verstappen') AS ver
    FROM {{ ref('driver_lap_progress') }}
    WHERE season = 2024 AND round = 1 AND lap = 57
)
SELECT * FROM comparison
WHERE EXISTS (
    SELECT 1 FROM {{ ref('fct_lap_times') }} WHERE season = 2024 AND round = 1
) AND (ham IS NULL OR ver IS NULL OR ABS(ham - ver - 50.324) > 0.0005)
