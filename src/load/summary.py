import logging

import pandas as pd

logger = logging.getLogger(__name__)

GROUP_COLUMNS = ["flight_date", "airline_code", "airline_name"]
DECIMAL_PLACES = 1


def build_summary(fact: pd.DataFrame) -> pd.DataFrame:
    """Build a daily flight summary per airline.

    Args:
        fact: Flight-level data with the grouping columns plus
            ``flight_id``, ``cancelled`` (0/1 or bool) and ``arrival_delay``.

    Returns:
        One row per date and airline, with flight count, cancelled count,
        average arrival delay and cancellation percentage.
    """
    summary = _aggregate_flights(fact)
    summary = _add_metrics(summary)

    logger.info("Daily summary created: %d rows", len(summary))
    return summary


def _aggregate_flights(fact: pd.DataFrame) -> pd.DataFrame:
    """Group flights by date and airline and aggregate them."""
    return fact.groupby(GROUP_COLUMNS, as_index=False).agg(
        flights=("flight_id", "count"),
        cancelled_flights=("cancelled", "sum"),
        avg_arrival_delay=("arrival_delay", "mean"),
    )


def _add_metrics(summary: pd.DataFrame) -> pd.DataFrame:
    """Round the average delay and add the cancellation percentage."""
    cancelled_ratio = summary["cancelled_flights"] / summary["flights"]

    return summary.assign(
        avg_arrival_delay=summary["avg_arrival_delay"].round(DECIMAL_PLACES),
        cancelled_percent=(cancelled_ratio * 100).round(DECIMAL_PLACES),
    )