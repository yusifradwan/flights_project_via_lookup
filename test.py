import pandas as pd
from sqlalchemy import text
from sqlalchemy import create_engine
from watermark import read_watermark , save_watermark, write_watermark
from src.config import load_config
from sqlalchemy.exc import SQLAlchemyError
config = load_config()
watermark = read_watermark()
engine = create_engine("sqlite:///data/source.db")
def get_latest_watermark(engine):
    query = text("""
        SELECT MAX(flight_date) AS last_date
        FROM flights
    """)

    with engine.connect() as conn:
        result = conn.execute(query).scalar()

    return result


latest_date = get_latest_watermark(engine)

print("Latest date in data:", latest_date)