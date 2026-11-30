# SmartCity Pulse

An interactive environmental data analytics platform built
with Python, FastAPI, Streamlit, MongoDB, and Docker.

SmartCity Pulse enables users to explore real-world air
quality monitoring data from the United States Environmental
Protection Agency (EPA).

## Project Highlights

- 93,603 EPA air quality monitoring records
- Two reporting years: 2025 and 2026
- Interactive geospatial visualization
- Dynamic geographic and pollutant filtering
- Historical matched-site comparisons
- Paginated REST API
- Indexed MongoDB queries
- Role-based database access
- Containerized three-tier architecture
- CSV data export

## Application Screenshots

### Dashboard Overview

![Dashboard Overview](docs/screenshots/dashboard.png)

### Interactive Geographic Map

![Interactive Geographic Map](docs/screenshots/map.png)

### Advanced Data Filtering

![Advanced Data Filtering](docs/screenshots/filters.png)

### Historical Comparison

![Historical Comparison](docs/screenshots/historical.png)

### FastAPI Documentation

![FastAPI Documentation](docs/screenshots/api-docs.png)

## Technology Stack

| Component | Technology |
|---|---|
| Programming | Python |
| Frontend | Streamlit |
| Backend | FastAPI |
| Database | MongoDB |
| Visualization | Plotly |
| Data Processing | Pandas |
| Containerization | Docker Compose |
| Version Control | Git and GitHub |

## System Architecture

```mermaid
flowchart TD
    A[User Browser] --> B[Streamlit Dashboard]
    B --> C[FastAPI REST API]
    C --> D[(MongoDB)]
    E[EPA AirData] --> F[Data Preprocessing]
    F --> G[Data Import]
    G --> D
```

## Dataset

Source: [EPA AirData](https://aqs.epa.gov/aqsweb/airdata/download_files.html)

The application uses annual concentration data
reported by air quality monitoring stations.

| Reporting Year | Records |
|---|---:|
| 2025 | 65,709 |
| 2026 | 27,894 |
| Total | 93,603 |

The 2026 dataset may be incomplete. Annual concentration
summaries do not represent real-time air quality or AQI.

## Application Features

### Interactive Dashboard

- Geographic monitoring station map
- State and city selection
- Pollutant selection
- Sampling duration and reporting standard filters
- Concentration distribution analysis
- Data completeness filtering
- Historical comparisons
- Downloadable CSV results

### REST API

| Endpoint | Description |
|---|---|
| /health | Application and database health |
| /api/summary | Dataset summary |
| /api/years | Available reporting years |
| /api/states | Available states |
| /api/pollutants | Available pollutants |
| /api/readings | Filtered and paginated records |
| /api/options/{field} | Dynamic filter options |
| /api/dashboard/readings | Dashboard-specific queries |
| /docs | Interactive API documentation |

### Security

- MongoDB authentication
- Restricted read-only API database account
- Database credentials isolated from the frontend
- Environment-based credential management
- Private database networking
- Localhost-bound application ports

## Performance Benchmark

Local benchmark using 93,603 database records.

Query: 2025 Minnesota PM2.5 monitoring records,
returning 100 records from 371 matching records.

| Metric | Result |
|---|---:|
| Timed requests | 10 |
| Mean response time | 38.61 ms |
| Median response time | 38.72 ms |
| Minimum response time | 34.44 ms |
| Maximum response time | 43.71 ms |

Measurements include local HTTP communication,
database queries, JSON serialization, and client parsing.

These results represent local testing, not production
cloud performance or concurrent-user load testing.

## Resource Usage

Measured during local operation.

| Service | Memory Usage |
|---|---:|
| MongoDB | 454.80 MiB |
| Streamlit | 66.84 MiB |
| FastAPI | 42.98 MiB |
| Total | 564.62 MiB |

## Installation

### Prerequisites

- Docker and Docker Compose
- Python 3.11 or newer
- Git

### Clone the Repository

```bash
git clone https://github.com/nitagiri/smartcity-pulse.git
cd smartcity-pulse
```

### Configure Environment

```bash
cp .env.example .env
```

Replace the placeholder passwords in .env with
strong, unique passwords.

### Install Data Processing Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r ingestion/requirements.txt
```

### Download Dataset

Download the annual concentration by monitor CSV
files for 2025 and 2026 from EPA AirData.

Extract and place them in data/epa/ as:

- annual_conc_by_monitor_2025.csv
- annual_conc_by_monitor_2026.csv

### Prepare Dataset

```bash
python ingestion/prepare_epa.py --year 2025
python ingestion/prepare_epa.py --year 2026
```

### Initialize MongoDB

```bash
docker compose up -d mongodb
```

Wait until MongoDB is healthy before continuing.

```bash
python ingestion/init_db.py
python ingestion/import_epa.py --year 2025
python ingestion/import_epa.py --year 2026
```

The import script skips years that already contain records.
If an import is interrupted, inspect the database before
attempting another import.

### Start Application

```bash
docker compose up -d --build
```

### Access Application

- Dashboard: http://localhost:8502
- REST API: http://localhost:8001
- Swagger documentation: http://localhost:8001/docs

### Stop Application

```bash
docker compose down
```

The database volume is preserved.

## Project Structure

```text
smartcity-pulse/
├── dashboard/
├── pulse_api/
├── ingestion/
│   ├── prepare_epa.py
│   ├── import_epa.py
│   ├── init_db.py
│   └── requirements.txt
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## Future Improvements

- Real-time environmental monitoring
- Automated data ingestion
- Environmental threshold notifications
- Concurrent-user performance testing
- Public cloud deployment
- Expanded historical dataset

## Author

Nita Giri

Computer Science | Software Engineering | Cybersecurity

GitHub: https://github.com/nitagiri

## Acknowledgments

United States Environmental Protection Agency (EPA)
for providing publicly accessible environmental data.
