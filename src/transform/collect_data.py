"""Pure transformations: clean, validate and enrich flights."""

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

CODE_COLUMNS = ["airline_code", "origin_airport", "destination_airport"]

FACT_COLUMNS = [
    "flight_id",
    "flight_date",
    "day_name",
    "departure_hour",
    "airline_code",
    "airline_name",
    "flight_number",
    "origin_airport",
    "origin_city",
    "destination_airport",
    "destination_city",
    "distance",
    "departure_delay",
    "arrival_delay",
    "cancelled",
    "status",
]


def clean_flights(df: pd.DataFrame) -> pd.DataFrame:
    """Remove duplicates, normalize codes and add day_name and departure_hour."""
    flights = df.drop_duplicates(subset=["flight_id"]).copy()
    logger.info("Removed %d duplicate flights", len(df) - len(flights))

    for column in CODE_COLUMNS:
        flights[column] = flights[column].astype("string").str.strip().str.upper()

    flights["day_name"] = pd.to_datetime(flights["flight_date"]).dt.day_name()
    flights["departure_hour"] = _extract_hour(flights["scheduled_departure"])
    return flights


def split_bad_rows(
    df: pd.DataFrame, airports: pd.DataFrame, max_reject_rate: float
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split flights into (good, rejected) based on their airport codes.

    Raise ValueError if the share of rejected rows exceeds max_reject_rate.
    """
    bad_origin = ~df["origin_airport"].isin(airports["IATA_CODE"])
    bad_destination = ~df["destination_airport"].isin(airports["IATA_CODE"])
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


def enrich_flights(
    flights: pd.DataFrame,
    airlines: pd.DataFrame,
    airports: pd.DataFrame,
    late_minutes: int,
) -> pd.DataFrame:
    """Add airline name, cities and status, then keep the fact columns."""
    df = _merge_lookup(
        flights, airlines, "airline_code", {"AIRLINE": "airline_name"}
    )
    df = _merge_lookup(df, airports, "origin_airport", {"CITY": "origin_city"})
    df = _merge_lookup(
        df, airports, "destination_airport", {"CITY": "destination_city"}
    )
    df["status"] = _flight_status(df, late_minutes)

    unknown_airlines = df["airline_name"].isna().sum()
    if unknown_airlines:
        logger.warning("Flights with unknown airline: %d", unknown_airlines)

    return df[FACT_COLUMNS].copy()


def _extract_hour(times: pd.Series) -> pd.Series:
    """Return the hour from 'H:MM' or 'HH:MM' text; anything else becomes <NA>."""
    hours = times.astype("string").str.strip().str.extract(
        r"^(\d{1,2}):", expand=False
    )
    return pd.to_numeric(hours).astype("Int64")


def _merge_lookup(
    df: pd.DataFrame, lookup: pd.DataFrame, key: str, columns: dict[str, str]
) -> pd.DataFrame:
    """Left-join lookup columns on key, matching it to the lookup's IATA_CODE."""
    renamed = lookup[["IATA_CODE", *columns]].rename(
        columns={"IATA_CODE": key, **columns}
    )
    return df.merge(renamed, on=key, how="left", validate="many_to_one")


def _flight_status(df: pd.DataFrame, late_minutes: int) -> np.ndarray:
    """Return the status of each flight; the first matching condition wins."""
    return np.select(
        [
            df["cancelled"] == 1,
            df["diverted"] == 1,
            df["arrival_delay"].isna(),
            df["arrival_delay"] >= late_minutes,
        ],
        ["Cancelled", "Diverted", "Unknown", "Late"],
        default="On time",
    )