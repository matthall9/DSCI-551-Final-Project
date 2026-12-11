USE metro_bike_share;

-- Run this after a practice session to restore the baseline
DROP INDEX idx_trips_start_station_time
ON trips;

ANALYZE TABLE trips;

SHOW INDEX FROM trips;