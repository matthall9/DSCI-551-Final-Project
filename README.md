# LA Metro Bike Share Database

This project converts public LA Metro Bike Share trip files and station metadata into a reproducible MySQL database with a Streamlit query interface.

It was completed as an individual project for DSCI 551: Foundations of Data Management at USC.

## Project Overview

The database contains:

- 219,025 trips from January through June 2025
- 95,916 trips from 2025 Q1
- 123,109 trips from 2025 Q2
- 456 station records
- 236 stations appearing as departure locations

The project focuses on:

- Relational database design
- Reproducible data cleaning and loading
- Primary- and foreign-key relationships
- Application-driven SQL queries
- B+ tree indexes
- Composite-index column order
- `EXPLAIN ANALYZE`
- Query-plan and performance comparison

## Data Source

The data comes from the official [Metro Bike Share data portal](https://bikeshare.metro.net/about/data/).

The repository includes:

- 2025 Q1 trip data
- 2025 Q2 trip data
- The station table updated October 15, 2026

Metro publishes one anonymized trip CSV per quarter and a separate station table. Because the station file is a current snapshot, its status information should not be interpreted as the historical status of each station during the 2025 trip period.

## Database Design

The database uses two main tables.

### `stations`

Stores each station once, including:

- Station ID
- Station name
- Go-live date
- Region
- Current status

### `trips`

Stores one row per trip, including:

- Trip ID
- Duration
- Start and end timestamps
- Starting and ending station IDs
- Coordinates
- Bike and pass information
- Route category
- Source quarter

`start_station_id` and `end_station_id` are foreign keys referencing `stations.station_id`.

This design avoids repeating station names, regions, opening dates, and statuses in every trip record. One station can be referenced by many trips, producing two many-to-one relationships: one for departure stations and one for destination stations.

## Query Interface

The Streamlit application retrieves all displayed results live from MySQL. None of the displayed query results are hardcoded.

It provides four views:

1. **Overview** — trips by quarter and bike type
2. **Busiest stations** — top departure stations within a selected date range
3. **Popular routes** — most common origin-destination station pairs
4. **Longest trips** — longest trips from a selected station and date range

## Physical-Design Experiment

The representative query asks:

> What were the ten longest trips departing from 7th & Flower during March 2025?

The baseline database uses a single-column index on `start_station_id`. MySQL can use that index to locate all trips from the selected station, but it must then filter those trips by date.

The improved design adds the following composite index:

```sql
CREATE INDEX idx_trips_start_station_time
ON trips (start_station_id, start_time);
```

The column order matches the query conditions:

1. An equality condition on `start_station_id`
2. A range condition on `start_time`

This allows MySQL to locate trips from the selected station during the selected date range directly.

In one representative run:

| Metric | Baseline | Composite index |
|---|---:|---:|
| Index rows read | 9,259 | 1,619 |
| Estimated cost | 2,345 | 729 |
| Execution time | 24.5 ms | 2.26 ms |

The composite index reduced the number of index rows read by approximately 82.5%.

The duration sort remains in the improved plan because the index is ordered by station and start time, not by trip duration. The index improves the filtering stage without eliminating the final sort.

## Repository Structure

```text
.
├── README.md
├── requirements.txt
├── app.py
├── load_data.py
├── data/
│   ├── metro-bike-share-stations-2026-10-15.csv
│   ├── metro-trips-2025-q1.csv
│   └── metro-trips-2025-q2.csv
├── sql/
│   ├── schema.sql
│   ├── 00_reset_experiment.sql
│   ├── 01_database_and_schema.sql
│   ├── 02_query_workload.sql
│   ├── 03_baseline_plan.sql
│   ├── 04_create_index.sql
│   └── 05_improved_plan.sql
└── docs/
    ├── project_proposal.pdf
    ├── final_report.docx
    └── final_report.pdf
```

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/matthall9/DSCI-551-Final-Project.git
cd DSCI-551-Final-Project
```

### 2. Create and activate a virtual environment

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install the dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Create the MySQL database

Open `sql/schema.sql` in MySQL Workbench and run the entire script.

This creates:

- The `metro_bike_share` database
- The `stations` table
- The `trips` table
- Primary keys
- Foreign keys
- Baseline indexes
- The nonnegative-duration constraint

### 5. Load the data

From the repository root, run:

```bash
python load_data.py
```

Enter the same local MySQL username and password used in MySQL Workbench.

The loader:

- Reads the three CSV files in `data`
- Standardizes column names and timestamps
- Removes blank and duplicate station rows
- Checks for duplicate trip IDs and negative durations
- Verifies station references
- Loads stations before trips
- Reports final row counts and loading time

A successful load should report:

```text
Stations in MySQL: 456
Trips in MySQL:    219,025
2025 Q1 trips:     95,916
2025 Q2 trips:     123,109
```

### 6. Run the Streamlit application

```bash
python -m streamlit run app.py
```

Open the local URL displayed in the terminal. Enter the local MySQL credentials if prompted.

## Reproducing the Index Experiment

For a newly created database, the composite index is initially absent.

Run these scripts in order using MySQL Workbench:

1. `01_database_and_schema.sql`
2. `02_query_workload.sql`
3. `03_baseline_plan.sql`
4. `04_create_index.sql`
5. `05_improved_plan.sql`

Compare the `EXPLAIN ANALYZE` output from scripts 3 and 5.

The baseline plan uses the single-column station index. The improved plan uses the composite station-and-time index.

After completing the experiment, run:

```text
00_reset_experiment.sql
```

This removes the composite index and restores the baseline database state.

Do not run the reset script when the composite index is already absent because there will be no index to drop.

## Documentation

- [Project proposal](docs/project_proposal.pdf)
- [Final report (PDF)](docs/final_report.pdf)
- [Final report (Word)](docs/final_report.docx)

## Author

Matthew Hall  
University of Southern California  
DSCI 551: Foundations of Data Management  
Fall 2026
