import logging
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from src.validate_schema import validate_schema

logger = logging.getLogger(__name__)


def read_lookup(
    path: str | Path,
    expected_columns: Sequence[str],
    sep: str = ",",
    chunksize: int = 10_000,
) -> pd.DataFrame:
    """Read a lookup CSV in chunks, validate its schema and return it.

    Raises:
        FileNotFoundError: if the file does not exist.
        pd.errors.EmptyDataError: if the file is completely empty.
        ValueError: if the reader yields no chunks.

    Any error raised by validate_schema is propagated.
    """
    path = Path(path)
    chunks: list[pd.DataFrame] = []
    total = 0

    try:
        with pd.read_csv(path, sep=sep, chunksize=chunksize) as reader:
            for num, chunk in enumerate(reader, start=1):
                if num == 1:
                    validate_schema(chunk, expected_columns, path.name)

                chunks.append(chunk)
                total += len(chunk)
                logger.info("%s | chunk %d: %d rows", path.name, num, len(chunk))
    except FileNotFoundError:
        logger.error("File not found: %s", path)
        raise
    except pd.errors.EmptyDataError:
        logger.error("File is empty: %s", path)
        raise

    if not chunks:
        raise ValueError(f"No data read from {path}")

    df = pd.concat(chunks)
    logger.info("Loaded %s: %d rows", path.name, total)
    return df