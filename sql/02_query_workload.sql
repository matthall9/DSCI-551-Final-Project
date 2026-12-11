USE metro_bike_share;

-- Query 1:
-- Which stations had the most departures during the data period?
SELECT
    s.station_id,
    s.station_name,
    s.region,
    COUNT(*) AS departure_count
FROM trips AS t
JOIN stations AS s
    ON t.start_station_id = s.station_id
WHERE t.start_time >= '2025-01-01'
  AND t.start_time < '2025-07-01'
GROUP BY
    s.station_id,
    s.station_name,
    s.region
ORDER BY departure_count DESC
LIMIT 10;

-- Query 2:
-- Which origin-destination pairs were most common?
SELECT
    origin.station_name AS origin,
    destination.station_name AS destination,
    COUNT(*) AS trip_count,
    ROUND(AVG(t.duration_minutes), 1) AS avg_duration_minutes
FROM trips AS t
JOIN stations AS origin
    ON t.start_station_id = origin.station_id
JOIN stations AS destination
    ON t.end_station_id = destination.station_id
WHERE t.start_time >= '2025-01-01'
  AND t.start_time < '2025-07-01'
GROUP BY
    origin.station_id,
    origin.station_name,
    destination.station_id,
    destination.station_name
ORDER BY trip_count DESC
LIMIT 15;