from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_and_ready():
    assert client.get("/health").json() == {"status": "ok"}
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json()["markets"] > 0


def test_cards():
    body = client.get("/cards").json()
    assert 10 <= len(body["cards"]) <= 20
    assert {c["kind"] for c in body["cards"]} <= {"taste", "vibe", "dealbreaker"}
    assert all(c["tag"] in body["tags"] for c in body["cards"])


def test_markets_list_and_detail():
    markets = client.get("/markets").json()
    assert len(markets) > 0
    first = markets[0]["id"]
    detail = client.get(f"/markets/{first}").json()
    assert detail["id"] == first and "tags" in detail
    assert client.get("/markets/does-not-exist").status_code == 404


def test_match_returns_ranked_results():
    r = client.post("/match", json={
        "answers": {"medieval": "yes", "castle_setting": "yes", "small_cosy": "yes", "big_crowds": "no"},
        "limit": 5})
    assert r.status_code == 200
    results = r.json()["results"]
    assert len(results) == 5
    scores = [x["score"] for x in results]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 100 for s in scores)
    top = results[0]
    assert top["label"] in {"Great match", "Good match", "Partial match", "Weak match"}
    assert top["wishes_total"] == 3 and 0 <= top["wishes_met"] <= 3


def test_match_returns_five_by_default():
    r = client.post("/match", json={"answers": {"lights": "yes"}})
    assert len(r.json()["results"]) == 5


def test_match_with_radius_only_returns_nearby():
    r = client.post("/match", json={"answers": {"lights": "yes"},
                                    "home": {"lat": 52.52, "lon": 13.405}, "radius_km": 50, "limit": 50})
    assert r.status_code == 200
    assert all(x["distance_km"] <= 50 for x in r.json()["results"])


def test_match_rejects_unknown_tag():
    r = client.post("/match", json={"answers": {"dragons": "yes"}})
    assert r.status_code == 422


def test_match_rejects_bad_answer_value():
    r = client.post("/match", json={"answers": {"lights": "definitely"}})
    assert r.status_code == 422


def test_match_rejects_bad_coordinates():
    r = client.post("/match", json={"answers": {"lights": "yes"}, "home": {"lat": 200, "lon": 0}})
    assert r.status_code == 422


def test_root_redirects_to_docs():
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 307 and r.headers["location"] == "/docs"
    assert client.get("/docs").status_code == 200