import json
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SOURCE_DB_URL = os.getenv("SOURCE_DB_URL")
WAREHOUSE_DB_URL = os.getenv("WAREHOUSE_DB_URL")
STAGING_DB_URL = os.getenv("STAGING_DB_URL")


def load_config():
    config_path = BASE_DIR / "config.json"
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)