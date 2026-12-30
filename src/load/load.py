import logging
from pathlib import Path
from src.config import load_config
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

logger = logging.getLogger(__name__)
config = load_config()
FACT_TABLE = "fact_flights"
SUMMARY_TABLE = "airline_daily_summary"
REJECTED_DIR = Path("rejected")

# `config` is expected to be defined elsewhere in the notebook


def load_tables(
    fact: pd.DataFrame,
    summary: pd.DataFrame,
    rejected: pd.DataFrame,
    engine: Engine,
) -> int:
    """Reload the flight tables for the date range in `fact`.

    Returns:
        The number of flights loaded.
    """
    date_range = {
        "first": fact["flight_date"].min(),
        "last": fact["flight_date"].max(),
    }

    # One transaction: both tables are updated together, or neither is
    with engine.begin() as conn:
        _replace_rows(conn, FACT_TABLE, fact, date_range, config["chunk_size"])
        _replace_rows(conn, SUMMARY_TABLE, summary, date_range)

    _save_rejected(rejected, date_range)

    logger.info("Loaded %s flights and %s summary rows", len(fact), len(summary))
    return len(fact)


def _replace_rows(
    conn: Connection,
    table: str,
    data: pd.DataFrame,
    date_range: dict,
    chunk_size: int | None = None,
) -> None:
    """Delete the rows in the date range, then insert the new ones."""
    delete_query = text(
        f"DELETE FROM {table} WHERE flight_date BETWEEN :first AND :last"
    )
    conn.execute(delete_query, date_range)
    data.to_sql(table, conn, if_exists="append", index=False, chunksize=chunk_size)


def _save_rejected(rejected: pd.DataFrame, date_range: dict) -> None:
    """Save the rejected rows to a CSV file named after the date range."""
    REJECTED_DIR.mkdir(exist_ok=True)
    file_name = f"rejected_{date_range['first']}_to_{date_range['last']}.csv"
    rejected.to_csv(REJECTED_DIR / file_name, index=False)