USE metro_bike_share;

-- Database size and coverage
SELECT
    COUNT(*) AS total_trips,
    MIN(start_time) AS earliest_trip,
    MAX(start_time) AS latest_trip,
    COUNT(DISTINCT start_station_id) AS departure_stations
FROM trips;

-- Rows loaded from each source file
SELECT
    source_quarter,
    COUNT(*) AS trip_count
FROM trips
GROUP BY source_quarter
ORDER BY source_quarter;

-- Implemented schema and constraints
SHOW CREATE TABLE stations;
SHOW CREATE TABLE trips;

-- Baseline indexes
SHOW INDEX FROM trips;