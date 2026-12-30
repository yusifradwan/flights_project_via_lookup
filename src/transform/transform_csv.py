import logging

import numpy as np
import pandas as pd
from sqlalchemy import create_engine

from src.config import load_config
from src.extract.extract_csv import read_lookup
from src.extract.sql import DATABASE_URL, extract_new_flights
from src.transform.transform import clean_flights
from watermark10 import read_watermark

logger = logging.getLogger(__name__)


def split_bad_rows(
    df: pd.DataFrame, airports: pd.DataFrame, max_reject_rate: float
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split flights into (good, rejected) based on their airport codes.

    Raise ValueError if the share of rejected rows exceeds max_reject_rate.
    """
    valid_codes = _normalize_codes(airports["IATA_CODE"])
    bad_origin = ~_normalize_codes(df["origin_airport"]).isin(valid_codes)
    bad_destination = ~_normalize_codes(df["destination_airport"]).isin(valid_codes)
    is_bad = bad_origin | bad_destination

    reject_rate = is_bad.mean() if len(df) else 0.0
    if reject_rate > max_reject_rate:
        raise ValueError(
            f"Reject rate {reject_rate:.1%} exceeds the limit {max_reject_rate:.1%}"
        )

    reasons = np.select(
        [bad_origin & bad_destination, bad_origin, bad_destination],
        ["unknown origin and destination", "unknown origin", "unknown destination"],
        default="",
    )
    good = df[~is_bad].copy()
    rejected = df[is_bad].assign(reject_reason=reasons[is_bad])

    logger.info("Good rows: %d, rejected rows: %d", len(good), len(rejected))
    return good, rejected


def _normalize_codes(codes: pd.Series) -> pd.Series:
    """Trim spaces and uppercase airport codes."""
    return codes.astype("string").str.strip().str.upper()


def run() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extract, clean and validate the new flights."""
    config = load_config()
    engine = create_engine(DATABASE_URL)
    airports = read_lookup(
        config["airports_path"], config["expected_columns"]["airports"]
    )

    flights = extract_new_flights(engine, read_watermark(), config["chunk_size"])
    clean = clean_flights(flights)
    return split_bad_rows(clean, airports, config["max_reject_rate"])


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    run()
