import json
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

FILE_PATH = Path("WaterMark.json")
DEFAULT_DATE = "1900-01-01"


def read_watermark() -> str:
    """Return the last saved date, or DEFAULT_DATE on the first run."""
    if not FILE_PATH.exists():
        return DEFAULT_DATE

    try:
        data = json.loads(FILE_PATH.read_text(encoding="utf-8"))
        return data["last_date"]
    except (json.JSONDecodeError, KeyError, TypeError):
        # Fail loudly: silently falling back would reload all the data
        logger.error("Invalid watermark file: %s", FILE_PATH)
        raise


def save_watermark(last_date: str) -> None:
    """Write to a temp file first, so a crash cannot leave a half-written file."""
    temp_path = FILE_PATH.with_suffix(".tmp")
    temp_path.write_text(
        json.dumps({"last_date": last_date}, indent=4), encoding="utf-8"
    )
    temp_path.replace(FILE_PATH)
    logger.info("Watermark saved: %s", last_date)


def write_watermark(df: pd.DataFrame, column: str = "flight_date") -> None:
    """Move the watermark to the latest date in df. It never moves backwards."""
    if df.empty:
        logger.info("No new data. Watermark unchanged.")
        return

    max_date = pd.to_datetime(df[column]).max()
    if pd.isna(max_date):
        logger.warning("No valid dates in '%s'. Watermark unchanged.", column)
        return

    last_date = max_date.strftime("%Y-%m-%d")
    # YYYY-MM-DD strings sort in date order
    if last_date <= read_watermark():
        logger.info("No newer date. Watermark unchanged.")
        return

    save_watermark(last_date)
