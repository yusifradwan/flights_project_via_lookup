
from src.logger import setup_logging
import pandas as pd 
logger = setup_logging()


df = pd.DataFrame({
    "IATA_CODE": ["AA", "BA"],
    "AIRLINE": ["American Airlines", "British Airways"]
})

def validate_schema(df, expected_columns, source_name):
    missing_columns = set(expected_columns) - set(df.columns)

    if missing_columns:
        error_message = (
            f"Schema validation failed for '{source_name}'. "
            f"Missing columns: {sorted(missing_columns)}"
        )

        logger.error(error_message)
        raise ValueError(error_message)

    logger.info("Schema validation passed for '%s'", source_name)

validate_schema(
    df,
    ["IATA_CODE", "AIRLINE"],
    "airlines.csv"
)