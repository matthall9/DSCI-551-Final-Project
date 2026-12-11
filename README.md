# DSCI-551-Final-Project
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

- relational database design
- reproducible data cleaning and loading
- primary and foreign-key relationships
- application-driven SQL queries
- B+ tree indexes
- composite-index column order
- `EXPLAIN ANALYZE`
- query-plan and performance comparison

## Data Source

The data comes from the official [Metro Bike Share data portal](https://bikeshare.metro.net/about/data/).

The repository includes:

- 2025 Q1 trip data
- 2025 Q2 trip data
- the station table updated October 15, 2026

Metro publishes one anonymized trip CSV per quarter and a separate station table.

## Database Design

The database uses two main tables:

### `stations`

Stores each station once, including:

- station ID
- station name
- go-live date
- region
- current status

### `trips`

Stores one row per trip, including:

- trip ID
- duration
- start and end timestamps
- starting and ending station IDs
- coordinates
- bike and pass information
- route category
- source quarter

`start_station_id` and `end_station_id` are foreign keys referencing `stations.station_id`.

## Query Interface

The Streamlit application retrieves all displayed results live from MySQL.

It provides four views:

1. **Overview** — trips by quarter and bike type
2. **Busiest stations** — top departure stations within a selected date range
3. **Popular routes** — most common origin-destination station pairs
4. **Longest trips** — longest trips from a selected station and date range

## Physical-Design Experiment

The representative query asks:

> What were the ten longest trips departing from 7th & Flower during March 2025?

The baseline uses a single-column index on `start_station_id`.

The improved design adds:

```sql
CREATE INDEX idx_trips_start_station_time
ON trips (start_station_id, start_time);
```

In one representative run:

| Metric | Baseline | Composite index |
|---|---:|---:|
| Index rows read | 9,259 | 1,619 |
| Estimated cost | 2,345 | 729 |
| Execution time | 24.5 ms | 2.26 ms |

The composite index reduced the number of index rows read by approximately 82.5%.

The duration sort remains because the index is ordered by station and start time rather than by duration.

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
git clone REPOSITORY_URL
cd metro_bike_share_project
```

Replace `REPOSITORY_URL` with this repository's URL.

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows:

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Create the MySQL database

Open `sql/schema.sql` in MySQL Workbench and run the entire script.

This creates:

- the `metro_bike_share` database
- the `stations` table
- the `trips` table
- primary keys
- foreign keys
- baseline indexes
- the nonnegative-duration constraint

### 5. Load the data

From the repository root, run:

```bash
python load_data.py
```

Enter the same local MySQL username and password used in Workbench.

The loader:

- reads the three CSV files in `data`
- standardizes column names and timestamps
- removes blank and duplicate station rows
- checks for duplicate trip IDs and negative durations
- verifies station references
- loads stations before trips
- reports final row counts and loading time

### 6. Run the Streamlit application

```bash
python -m streamlit run app.py
```

Open the displayed local URL, enter the MySQL credentials, and click **Connect to MySQL**.

## Reproducing the Index Experiment

For a newly created database, the composite index is initially absent.

Run the scripts in this order using MySQL Workbench:

1. `01_database_and_schema.sql`
2. `02_query_workload.sql`
3. `03_baseline_plan.sql`
4. `04_create_index.sql`
5. `05_improved_plan.sql`

Compare the output of scripts 3 and 5.

After completing the experiment, run:

```text
00_reset_experiment.sql
```

This removes the composite index and restores the baseline state.

Do not run the reset script when the composite index is already absent, because there will be no index to drop.

## Documentation

- [`docs/project_proposal.pdf`](docs/project_proposal.pdf)
- [`docs/final_report.pdf`](docs/final_report.pdf)

## Author

Matthew Hall  
University of Southern California  
DSCI 551: Foundations of Data Management  
Fall 2026
