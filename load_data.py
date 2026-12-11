"""Clean and load LA Metro Bike Share data into the local MySQL database."""

from getpass import getpass
from pathlib import Path
from time import perf_counter

import pandas as pd


DATA_DIR = Path(__file__).resolve().parent / "data"
STATION_FILE = DATA_DIR / "metro-bike-share-stations-2026-10-15.csv"
TRIP_FILES = {
    "2025-Q1": DATA_DIR / "metro-trips-2025-q1.csv",
    "2025-Q2": DATA_DIR / "metro-trips-2025-q2.csv",
}


def clean_stations() -> pd.DataFrame:
    """Read the station snapshot and map its columns to the MySQL schema."""
    stations = pd.read_csv(STATION_FILE, encoding="cp1252")
    stations.columns = stations.columns.str.strip()

    stations = stations.dropna(subset=["Kiosk ID", "Kiosk Name"]).copy()
    stations["Kiosk ID"] = stations["Kiosk ID"].astype(int)
    stations = stations.drop_duplicates(subset=["Kiosk ID"], keep="first")

    stations["Go Live Date"] = pd.to_datetime(
        stations["Go Live Date"], errors="coerce"
    ).dt.date

    stations = stations.rename(
        columns={
            "Kiosk ID": "station_id",
            "Kiosk Name": "station_name",
            "Go Live Date": "go_live_date",
            "Region": "region",
            "Status": "current_status",
        }
    )

    return stations[
        [
            "station_id",
            "station_name",
            "go_live_date",
            "region",
            "current_status",
        ]
    ]


def clean_trips() -> pd.DataFrame:
    """Read both quarterly trip files, validate them, and combine them."""
    frames = []
    for quarter, path in TRIP_FILES.items():
        frame = pd.read_csv(path)
        frame["source_quarter"] = quarter
        frames.append(frame)

    trips = pd.concat(frames, ignore_index=True)
    trips = trips.rename(
        columns={
            "duration": "duration_minutes",
            "start_station": "start_station_id",
            "end_station": "end_station_id",
            "plan_duration": "plan_duration_days",
            "trip_route_category": "route_category",
        }
    )

    trips["start_time"] = pd.to_datetime(trips["start_time"], errors="raise")
    trips["end_time"] = pd.to_datetime(trips["end_time"], errors="raise")

    if trips["trip_id"].duplicated().any():
        duplicate_count = int(trips["trip_id"].duplicated().sum())
        raise ValueError(f"Found {duplicate_count} duplicate trip IDs")

    if (trips["duration_minutes"] < 0).any():
        raise ValueError("Found a negative trip duration")

    return trips[
        [
            "trip_id",
            "duration_minutes",
            "start_time",
            "end_time",
            "start_station_id",
            "start_lat",
            "start_lon",
            "end_station_id",
            "end_lat",
            "end_lon",
            "bike_id",
            "plan_duration_days",
            "route_category",
            "passholder_type",
            "bike_type",
            "source_quarter",
        ]
    ]


def validate_station_references(stations: pd.DataFrame, trips: pd.DataFrame) -> None:
    """Stop before loading if a trip references an absent station."""
    known_ids = set(stations["station_id"])
    used_ids = set(trips["start_station_id"]) | set(trips["end_station_id"])
    unmatched = sorted(used_ids - known_ids)
    if unmatched:
        raise ValueError(f"Unmatched station IDs: {unmatched}")


def main() -> None:
    from sqlalchemy import URL, create_engine, text

    print("Reading and cleaning source files...")
    stations = clean_stations()
    trips = clean_trips()
    validate_station_references(stations, trips)

    print(f"Usable stations: {len(stations):,}")
    print(f"Trips to load:   {len(trips):,}")
    print(f"Duplicate trip IDs: {trips['trip_id'].duplicated().sum():,}")
    print(f"Missing start coordinates: {trips['start_lat'].isna().sum():,}")
    print(f"Missing end coordinates:   {trips['end_lat'].isna().sum():,}")
    print(
        "Trip date range: "
        f"{trips['start_time'].min()} through {trips['start_time'].max()}"
    )

    mysql_user = input("MySQL username [root]: ").strip() or "root"
    mysql_password = getpass("MySQL password: ")

    connection_url = URL.create(
        "mysql+pymysql",
        username=mysql_user,
        password=mysql_password,
        host="localhost",
        port=3306,
        database="metro_bike_share",
    )
    engine = create_engine(connection_url, pool_pre_ping=True)

    started = perf_counter()
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM trips"))
        connection.execute(text("DELETE FROM stations"))

    print("Loading stations...")
    stations.to_sql(
        "stations",
        engine,
        if_exists="append",
        index=False,
        chunksize=500,
        method="multi",
    )

    print("Loading trips (this can take several minutes)...")
    trips.to_sql(
        "trips",
        engine,
        if_exists="append",
        index=False,
        chunksize=1_000,
        method="multi",
    )

    with engine.connect() as connection:
        station_count = connection.execute(
            text("SELECT COUNT(*) FROM stations")
        ).scalar_one()
        trip_count = connection.execute(text("SELECT COUNT(*) FROM trips")).scalar_one()
        q1_count = connection.execute(
            text("SELECT COUNT(*) FROM trips WHERE source_quarter = '2025-Q1'")
        ).scalar_one()
        q2_count = connection.execute(
            text("SELECT COUNT(*) FROM trips WHERE source_quarter = '2025-Q2'")
        ).scalar_one()

    elapsed = perf_counter() - started
    print("\nLoad complete.")
    print(f"Stations in MySQL: {station_count:,}")
    print(f"Trips in MySQL:    {trip_count:,}")
    print(f"2025 Q1 trips:     {q1_count:,}")
    print(f"2025 Q2 trips:     {q2_count:,}")
    print(f"Database load time: {elapsed:.1f} seconds")


if __name__ == "__main__":
    main()
