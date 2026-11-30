"""Loads taxonomy + market data from JSON files.

DATA_DIR defaults to the repo's data/ folder; in the container it is /app/data.
Later (step 3) this is the one place that changes when data moves to a database.
"""
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[3] / "data"


@dataclass(frozen=True)
class Dataset:
    taxonomy: dict
    markets: list[dict]

    @property
    def tags(self) -> dict:
        return self.taxonomy["tags"]

    @property
    def cards(self) -> list[dict]:
        return self.taxonomy["cards"]

    def market(self, market_id: str) -> dict | None:
        return next((m for m in self.markets if m["id"] == market_id), None)


def load_dataset(data_dir: str | Path | None = None) -> Dataset:
    d = Path(data_dir or os.environ.get("DATA_DIR") or DEFAULT_DATA_DIR)
    taxonomy = json.loads((d / "taxonomy.json").read_text(encoding="utf-8"))
    markets_file = d / "markets.json"
    if not markets_file.exists():
        markets_file = d / "markets.seed.json"
    markets = json.loads(markets_file.read_text(encoding="utf-8"))["markets"]
    _validate(taxonomy, markets)
    return Dataset(taxonomy=taxonomy, markets=markets)


def _validate(taxonomy: dict, markets: list[dict]) -> None:
    """Fail fast on broken data instead of serving wrong matches."""
    known = set(taxonomy["tags"])
    ids = set()
    for m in markets:
        for field in ("id", "name", "lat", "lon", "tags"):
            if field not in m:
                raise ValueError(f"market {m.get('id', '?')} is missing '{field}'")
        if m["id"] in ids:
            raise ValueError(f"duplicate market id {m['id']}")
        ids.add(m["id"])
        unknown = set(m["tags"]) - known
        if unknown:
            raise ValueError(f"market {m['id']} has unknown tags {sorted(unknown)}")
        if not (-90 <= m["lat"] <= 90 and -180 <= m["lon"] <= 180):
            raise ValueError(f"market {m['id']} has invalid coordinates")


@lru_cache
def get_dataset() -> Dataset:
    return load_dataset()
