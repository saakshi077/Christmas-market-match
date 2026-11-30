"""Data-quality checks. These run in CI so broken market data never gets deployed."""
import json

import pytest

from services.api.app.data import load_dataset


def test_real_dataset_is_valid():
    ds = load_dataset()
    assert len(ds.markets) >= 10
    for m in ds.markets:
        assert 47 <= m["lat"] <= 55.1 and 5.8 <= m["lon"] <= 15.1, f"{m['id']} is outside Germany"


def test_rejects_unknown_tag(tmp_path):
    (tmp_path / "taxonomy.json").write_text(json.dumps({"tags": {"lights": {"label": "L"}}, "cards": []}))
    (tmp_path / "markets.json").write_text(json.dumps({"markets": [
        {"id": "x", "name": "X", "lat": 50, "lon": 10, "tags": {"unicorns": True}}]}))
    with pytest.raises(ValueError, match="unknown tags"):
        load_dataset(tmp_path)


def test_rejects_duplicate_ids(tmp_path):
    (tmp_path / "taxonomy.json").write_text(json.dumps({"tags": {}, "cards": []}))
    m = {"id": "x", "name": "X", "lat": 50, "lon": 10, "tags": {}}
    (tmp_path / "markets.json").write_text(json.dumps({"markets": [m, m]}))
    with pytest.raises(ValueError, match="duplicate"):
        load_dataset(tmp_path)
