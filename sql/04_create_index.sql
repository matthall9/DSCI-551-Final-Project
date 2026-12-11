USE metro_bike_share;

-- Add a composite index that matches the station equality
-- condition followed by the start-time range condition.
CREATE INDEX idx_trips_start_station_time
ON trips (start_station_id, start_time);

-- Refresh optimizer statistics after the physical-design change.
ANALYZE TABLE trips;

SHOW INDEX FROM trips;