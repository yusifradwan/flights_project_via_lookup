# ✈️ Flights ETL Pipeline

An incremental ETL pipeline built with Python, pandas and SQLAlchemy. It extracts new flights, cleans and validates them, builds a daily airline summary and loads both into a warehouse.

## Architecture

```mermaid
flowchart TD
    subgraph Sources
        DB[("source.db<br/>flights")]
        AL["airlines.csv"]
        AP["airports.csv"]
    end

    WM["WaterMark.json"]

    subgraph Extract
        E1["Extract flights newer<br/>than the watermark"]
        E2["Read lookups and<br/>validate their schema"]
    end

    subgraph Transform
        T1["Clean: deduplicate,<br/>day_name, departure_hour"]
        T2{"Known airport<br/>codes?"}
        T3["Add airline_name"]
        T4["Build daily summary"]
    end

    subgraph Load["Load (single transaction)"]
        F[("fact_flights")]
        S[("airline_daily_summary")]
    end

    R["rejected/*.csv"]

    WM --> E1
    DB --> E1 --> T1 --> T2
    AL --> E2
    AP --> E2
    E2 -. airports .-> T2
    E2 -. airlines .-> T3
    T2 -- yes --> T3 --> T4
    T3 --> F
    T4 --> S
    T2 -- no --> R
    F -- on success --> WM
    S -- on success --> WM
```

## Features

- **Incremental loading:** only flights newer than the watermark are extracted.
- **Data quality:** schema validation, duplicate removal and airport code checks. The run stops if rejected rows exceed `max_reject_rate`.
- **Safe reloads:** the loaded date range is replaced inside one transaction.
- **Failure recovery:** the watermark moves only after a successful load.
- **Logging:** to the console and `logs/pipeline.log`.

## Project Structure

```text
├── main.py                  # Pipeline orchestration
├── watermark10.py           # Read and update the watermark
├── config.json              # Paths and thresholds
├── requirements.txt
├── data/                    # source.db, airlines.csv, airports.csv
└── src/
    ├── config.py
    ├── logger.py
    ├── validate_schema.py
    ├── extract/             # sql.py, extract_csv.py
    ├── transform/           # transform.py, transform_csv.py
    └── load/                # summary.py, load.py
```

## Getting Started

```bash
git clone https://github.com/yusifradwan/flights_project_via_lookup.git
cd flights_project_via_lookup
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
STAGING_DB_URL=your_staging_url
WAREHOUSE_DB_URL=sqlite:///data/warehouse.db
# Optional, defaults to sqlite:///data/source.db
# SOURCE_DB_URL=
```

Run the pipeline:

```bash
python main.py
```

## Configuration (`config.json`)

| Key | Description |
|---|---|
| `airlines_path`, `airports_path` | Lookup file locations |
| `chunk_size` | Rows per read and write batch |
| `max_reject_rate` | Maximum share of rejected rows (0.05 = 5%) |
| `expected_columns` | Required columns in each lookup file |
| `late_minutes` | Reserved, not used yet |

## Sample Run

| Metric | Value |
|---|---|
| Extracted flights | 901,159 |
| Duplicates removed | 2,000 |
| Rejected rows | 3,000 (0.33%) |
| Loaded flights | 896,159 |
| Summary rows | 826 |
| New watermark | 2015-02-28 |

## Known Limitations

- Late-arriving flights dated on or before the watermark are not picked up.
- The staging layer is not part of the pipeline yet.

## Roadmap

- [ ] Staging layer
- [ ] Unit tests
- [ ] Scheduled runs

## 🌟 About Me

Hi, I'm **Yousef Radwan**, an aspiring Data Engineer and AI graduate, passionate about building data pipelines and working with data.
