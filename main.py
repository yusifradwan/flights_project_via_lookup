import logging
import os

import pandas as pd
from sqlalchemy import create_engine

from src.config import BASE_DIR, SOURCE_DB_URL, WAREHOUSE_DB_URL, load_config
from src.extract.extract_csv import read_lookup
from src.extract.sql import DATABASE_URL, extract_new_flights
from src.logger import setup_logging
# Change the next three paths if your files have different names
from src.load.load import FACT_TABLE, SUMMARY_TABLE, load_tables
from src.load.summary import build_summary
from src.transform.transform_csv import split_bad_rows
from src.transform.transform import clean_flights
from watermark10 import read_watermark, write_watermark

logger = logging.getLogger(__name__)


def read_lookups(config: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read the airlines and airports lookup files."""
    airlines, airports = (
        read_lookup(
            BASE_DIR / config[f"{name}_path"],
            config["expected_columns"][name],
        )
        for name in ("airlines", "airports")
    )
    return airlines, airports


def add_airline_names(flights: pd.DataFrame, airlines: pd.DataFrame) -> pd.DataFrame:
    """Add airline_name. Unknown codes are kept as 'Unknown'."""
    names = pd.Series(
        airlines["AIRLINE"].to_numpy(),
        index=airlines["IATA_CODE"].str.strip().str.upper(),
    )
    names = names[~names.index.duplicated()]
    return flights.assign(
        airline_name=flights["airline_code"].map(names).fillna("Unknown")
    )


def create_missing_tables(tables: dict[str, pd.DataFrame], engine) -> None:
    """Create empty target tables on the first run; existing ones are untouched."""
    for name, data in tables.items():
        data.head(0).to_sql(name, engine, if_exists="append", index=False)


def run_pipeline() -> None:
    """Extract, transform, validate, load, then move the watermark."""
    if not WAREHOUSE_DB_URL:
        raise ValueError("WAREHOUSE_DB_URL is missing from .env")

    config = load_config()
    source = create_engine(SOURCE_DB_URL or DATABASE_URL)
    warehouse = create_engine(WAREHOUSE_DB_URL)

    flights = extract_new_flights(source, read_watermark(), config["chunk_size"])
    if flights.empty:
        logger.info("No new flights. Nothing to load.")
        return

    airlines, airports = read_lookups(config)
    clean = clean_flights(flights)
    fact, rejected = split_bad_rows(clean, airports, config["max_reject_rate"])
    fact = add_airline_names(fact, airlines)
    summary = build_summary(fact)

    create_missing_tables({FACT_TABLE: fact, SUMMARY_TABLE: summary}, warehouse)
    load_tables(fact, summary, rejected, warehouse)

    # Only after a successful load, so a failed run is retried next time
    write_watermark(clean)


def main() -> None:
    # The watermark, rejected files and SQLite paths are relative to the project
    os.chdir(BASE_DIR)
    setup_logging()
    try:
        run_pipeline()
    except Exception:
        logger.exception("Pipeline failed")
        raise SystemExit(1)
    logger.info("Pipeline finished successfully")


if __name__ == "__main__":
    main()