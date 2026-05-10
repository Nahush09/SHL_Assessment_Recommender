from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog.json"


@lru_cache(maxsize=1)
def load_catalog() -> list[dict[str, Any]]:
    if not CATALOG_PATH.exists():
        raise RuntimeError(
            f"Catalog file not found at {CATALOG_PATH}. Run: python scripts\\scrape_catalog.py"
        )
    with CATALOG_PATH.open("r", encoding="utf-8") as f:
        records = json.load(f)
    if not isinstance(records, list) or not records:
        raise RuntimeError("Catalog is empty or malformed.")
    return records
