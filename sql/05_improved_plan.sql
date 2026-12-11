USE metro_bike_share;

-- Rerun the same query after adding the composite index.

EXPLAIN ANALYZE
SELECT
    t.trip_id,
    t.start_time,
    t.duration_minutes,
    t.bike_type,
    t.passholder_type
FROM trips AS t
WHERE t.start_station_id = 3005
  AND t.start_time >= '2025-03-01'
  AND t.start_time < '2025-04-01'
ORDER BY t.duration_minutes DESC
LIMIT 10;