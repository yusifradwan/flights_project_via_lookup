import logging

import pandas as pd
from sqlalchemy import create_engine

from src.config import load_config
from src.extract.sql import DATABASE_URL, extract_new_flights
from watermark10 import read_watermark

logger = logging.getLogger(__name__)


def clean_flights(df: pd.DataFrame) -> pd.DataFrame:
    """Remove duplicate flights and add day_name and departure_hour."""
    flights = df.drop_duplicates(subset=["flight_id"]).copy()
    logger.info("Removed %d duplicate flights", len(df) - len(flights))

    flights["airline_code"] = flights["airline_code"].str.strip().str.upper()
    flights["day_name"] = pd.to_datetime(flights["flight_date"]).dt.day_name()
    flights["departure_hour"] = _extract_hour(flights["scheduled_departure"])

    logger.info("Clean rows: %d", len(flights))
    return flights


def _extract_hour(times: pd.Series) -> pd.Series:
    """Return the hour from 'H:MM' or 'HH:MM' text; anything else becomes <NA>."""
    hours = times.astype("string").str.strip().str.extract(
        r"^(\d{1,2}):", expand=False
    )
    return pd.to_numeric(hours).astype("Int64")


def show_data(df: pd.DataFrame) -> None:
    """Print a quick overview of the data."""
    print("Shape:", df.shape)
    print("\nInfo:")
    df.info()
    print("\nFirst rows:\n", df.head())
    print("\nMissing values:\n", df.isna().sum())
    print("\nDuplicated rows:", df.duplicated().sum())


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    config = load_config()
    engine = create_engine(DATABASE_URL)

    flights = extract_new_flights(engine, read_watermark(), config["chunk_size"])
    show_data(clean_flights(flights))


if __name__ == "__main__":
    main()