import logging

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.config import load_config
from watermark10 import read_watermark

logger = logging.getLogger(__name__)

DATABASE_URL = "sqlite:///data/source.db"

NEW_FLIGHTS_QUERY = text("""
    SELECT *
    FROM flights
    WHERE flight_date > :last_date
""")


def extract_new_flights(
    engine: Engine, last_date: str, chunk_size: int
) -> pd.DataFrame:
    """Return the flights newer than last_date, reading them in chunks."""
    logger.info("Extracting flights newer than %s", last_date)

    try:
        chunks = pd.read_sql(
            NEW_FLIGHTS_QUERY,
            engine,
            params={"last_date": last_date},
            chunksize=chunk_size,
        )
        flights = pd.concat(chunks, ignore_index=True)
    except SQLAlchemyError:
        logger.exception("Database extraction failed")
        raise

    logger.info("Extracted %d new flights", len(flights))
    return flights


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    config = load_config()
    engine = create_engine(DATABASE_URL)

    flights = extract_new_flights(engine, read_watermark(), config["chunk_size"])
    # Load the flights here, then call write_watermark(flights)


if __name__ == "__main__":
    main()