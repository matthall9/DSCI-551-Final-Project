-- LA Metro Bike Share database schema

CREATE DATABASE IF NOT EXISTS metro_bike_share;
USE metro_bike_share;

CREATE TABLE IF NOT EXISTS stations (
    station_id INT NOT NULL,
    station_name VARCHAR(150) NOT NULL,
    go_live_date DATE NULL,
    region VARCHAR(80) NULL,
    current_status VARCHAR(30) NULL,

    PRIMARY KEY (station_id)
);

CREATE TABLE IF NOT EXISTS trips (
    trip_id BIGINT NOT NULL,
    duration_minutes DECIMAL(8, 2) NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    start_station_id INT NULL,
    start_lat DECIMAL(9, 6) NULL,
    start_lon DECIMAL(9, 6) NULL,
    end_station_id INT NULL,
    end_lat DECIMAL(9, 6) NULL,
    end_lon DECIMAL(9, 6) NULL,
    bike_id INT NULL,
    plan_duration_days INT NULL,
    route_category VARCHAR(30) NULL,
    passholder_type VARCHAR(60) NULL,
    bike_type VARCHAR(40) NULL,
    source_quarter VARCHAR(7) NOT NULL,

    PRIMARY KEY (trip_id),

    INDEX idx_trips_start_station_single (start_station_id),
    INDEX idx_trips_end_station (end_station_id),

    CONSTRAINT fk_trips_start_station
        FOREIGN KEY (start_station_id)
        REFERENCES stations(station_id),

    CONSTRAINT fk_trips_end_station
        FOREIGN KEY (end_station_id)
        REFERENCES stations(station_id),

    CONSTRAINT chk_duration_nonnegative
        CHECK (duration_minutes >= 0)
);
