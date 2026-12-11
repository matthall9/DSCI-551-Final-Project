"""Streamlit interface for the LA Metro Bike Share MySQL project."""

from datetime import date

import pandas as pd
import streamlit as st
from sqlalchemy import URL, create_engine, text


st.set_page_config(page_title="LA Metro Bike Share Explorer", layout="wide")
st.title("LA Metro Bike Share Explorer")
st.caption("Trips from January through June 2025, retrieved live from MySQL")


@st.cache_resource
def get_engine(username: str, password: str):
    connection_url = URL.create(
        "mysql+pymysql",
        username=username,
        password=password,
        host="localhost",
        port=3306,
        database="metro_bike_share",
    )
    return create_engine(connection_url, pool_pre_ping=True)


def run_query(engine, sql: str, params=None) -> pd.DataFrame:
    with engine.connect() as connection:
        return pd.read_sql(text(sql), connection, params=params or {})


st.sidebar.header("Database connection")
username = st.sidebar.text_input("MySQL username", value="root")
password = st.sidebar.text_input("MySQL password", type="password")

if "connected" not in st.session_state:
    st.session_state.connected = False

if st.sidebar.button("Connect to MySQL", type="primary"):
    try:
        candidate_engine = get_engine(username, password)
        with candidate_engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        st.session_state.connected = True
        st.sidebar.success("Connected")
    except Exception as error:
        st.session_state.connected = False
        st.sidebar.error(f"Connection failed: {error}")

if not st.session_state.connected:
    st.info("Enter the same MySQL credentials used in Workbench, then click Connect to MySQL.")
    st.stop()

engine = get_engine(username, password)

overview = run_query(
    engine,
    """
    SELECT
        COUNT(*) AS total_trips,
        COUNT(DISTINCT start_station_id) AS departure_stations,
        MIN(start_time) AS first_trip,
        MAX(start_time) AS last_trip
    FROM trips
    """,
).iloc[0]

metric_columns = st.columns(4)
metric_columns[0].metric("Trips", f"{int(overview['total_trips']):,}")
metric_columns[1].metric(
    "Departure stations", f"{int(overview['departure_stations']):,}"
)
metric_columns[2].metric("First trip", str(pd.Timestamp(overview["first_trip"]).date()))
metric_columns[3].metric("Last trip", str(pd.Timestamp(overview["last_trip"]).date()))

tab_overview, tab_stations, tab_routes, tab_longest = st.tabs(
    ["Overview", "Busiest stations", "Popular routes", "Longest trips"]
)

with tab_overview:
    st.subheader("Trips by quarter and bike type")
    quarter_counts = run_query(
        engine,
        """
        SELECT source_quarter, bike_type, COUNT(*) AS trip_count
        FROM trips
        GROUP BY source_quarter, bike_type
        ORDER BY source_quarter, bike_type
        """,
    )
    chart_data = quarter_counts.pivot(
        index="source_quarter", columns="bike_type", values="trip_count"
    )
    st.bar_chart(chart_data)
    st.dataframe(quarter_counts, hide_index=True, use_container_width=True)

with tab_stations:
    st.subheader("Busiest departure stations")
    station_start, station_end, station_limit = st.columns(3)
    start_date = station_start.date_input(
        "Start date", value=date(2025, 1, 1), key="station_start"
    )
    end_date = station_end.date_input(
        "End date", value=date(2025, 6, 30), key="station_end"
    )
    top_n = station_limit.slider("Number of stations", 5, 25, 10)

    busiest = run_query(
        engine,
        """
        SELECT
            s.station_id,
            s.station_name,
            s.region,
            COUNT(*) AS departure_count
        FROM trips AS t
        JOIN stations AS s
            ON t.start_station_id = s.station_id
        WHERE t.start_time >= :start_date
          AND t.start_time < DATE_ADD(:end_date, INTERVAL 1 DAY)
        GROUP BY s.station_id, s.station_name, s.region
        ORDER BY departure_count DESC
        LIMIT :top_n
        """,
        {"start_date": start_date, "end_date": end_date, "top_n": top_n},
    )
    st.bar_chart(busiest.set_index("station_name")["departure_count"])
    st.dataframe(busiest, hide_index=True, use_container_width=True)

with tab_routes:
    st.subheader("Most common origin-destination pairs")
    route_start, route_end = st.columns(2)
    start_date = route_start.date_input(
        "Start date", value=date(2025, 1, 1), key="route_start"
    )
    end_date = route_end.date_input(
        "End date", value=date(2025, 6, 30), key="route_end"
    )

    routes = run_query(
        engine,
        """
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
        WHERE t.start_time >= :start_date
          AND t.start_time < DATE_ADD(:end_date, INTERVAL 1 DAY)
        GROUP BY
            origin.station_id,
            origin.station_name,
            destination.station_id,
            destination.station_name
        ORDER BY trip_count DESC
        LIMIT 15
        """,
        {"start_date": start_date, "end_date": end_date},
    )
    st.dataframe(routes, hide_index=True, use_container_width=True)

with tab_longest:
    st.subheader("Longest trips from a selected station")
    stations = run_query(
        engine,
        """
        SELECT DISTINCT s.station_id, s.station_name
        FROM stations AS s
        JOIN trips AS t ON t.start_station_id = s.station_id
        ORDER BY s.station_name
        """,
    )
    station_options = {
        f"{row.station_name} ({row.station_id})": int(row.station_id)
        for row in stations.itertuples()
    }
    default_label = next(
        label for label, station_id in station_options.items() if station_id == 3005
    )
    selected_label = st.selectbox(
        "Departure station",
        station_options,
        index=list(station_options).index(default_label),
    )
    longest_start, longest_end = st.columns(2)
    start_date = longest_start.date_input(
        "Start date", value=date(2025, 3, 1), key="longest_start"
    )
    end_date = longest_end.date_input(
        "End date", value=date(2025, 3, 31), key="longest_end"
    )

    longest = run_query(
        engine,
        """
        SELECT
            t.trip_id,
            t.start_time,
            destination.station_name AS destination,
            t.duration_minutes,
            t.bike_type,
            t.passholder_type
        FROM trips AS t
        JOIN stations AS destination
            ON t.end_station_id = destination.station_id
        WHERE t.start_station_id = :station_id
          AND t.start_time >= :start_date
          AND t.start_time < DATE_ADD(:end_date, INTERVAL 1 DAY)
        ORDER BY t.duration_minutes DESC
        LIMIT 10
        """,
        {
            "station_id": station_options[selected_label],
            "start_date": start_date,
            "end_date": end_date,
        },
    )
    st.dataframe(longest, hide_index=True, use_container_width=True)
