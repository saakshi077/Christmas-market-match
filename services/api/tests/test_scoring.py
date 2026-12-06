import pytest

from app.scoring import haversine_km, match_label, rank, score_market

TAGS = {t: {"label": t.title()} for t in ("medieval", "handcrafts", "small_cosy", "big_crowds", "ice_skating", "big_city")}
CARDS = [
    {"tag": "medieval", "kind": "taste"},
    {"tag": "handcrafts", "kind": "taste"},
    {"tag": "small_cosy", "kind": "taste"},
    {"tag": "ice_skating", "kind": "taste"},
    {"tag": "big_crowds", "kind": "dealbreaker"},
    {"tag": "big_city", "kind": "vibe"},
]


def mk(id, **tags):
    return {"id": id, "name": id, "lat": 50.0, "lon": 10.0, "tags": tags}


def test_perfect_match_scores_100():
    m = mk("a", medieval=True, handcrafts=True)
    s = score_market(m, {"medieval": "yes", "handcrafts": "yes"}, CARDS, TAGS)
    assert s.pct == 100
    assert s.confidence == 1.0
    assert s.matched == ["Medieval", "Handcrafts"]


def test_unknown_gets_partial_credit_not_zero():
    m = mk("a")  # no tags known at all
    s = score_market(m, {"medieval": "yes"}, CARDS, TAGS)
    assert s.pct == 30
    assert s.confidence == 0.0
    assert s.unknown == ["Medieval"]


def test_known_false_gets_zero():
    m = mk("a", medieval=False)
    s = score_market(m, {"medieval": "yes"}, CARDS, TAGS)
    assert s.pct == 0
    assert s.confidence == 1.0


def test_maybe_counts_half():
    m = mk("a", medieval=True)  # handcrafts unknown
    s = score_market(m, {"medieval": "yes", "handcrafts": "maybe"}, CARDS, TAGS)
    # (1 + 0.5*0.3) / 1.5 = 0.7667
    assert s.pct == 77


def test_dealbreaker_penalises_market_that_has_it():
    calm = mk("calm", medieval=True, big_crowds=False)
    busy = mk("busy", medieval=True, big_crowds=True)
    answers = {"medieval": "yes", "big_crowds": "no"}
    assert score_market(calm, answers, CARDS, TAGS).pct == 100
    s = score_market(busy, answers, CARDS, TAGS)
    assert s.pct == 60
    assert s.warnings == ["Big_Crowds"]


def test_dealbreaker_unknown_is_small_penalty():
    m = mk("a", medieval=True)
    assert score_market(m, {"medieval": "yes", "big_crowds": "no"}, CARDS, TAGS).pct == 92


def test_dealbreaker_yes_has_no_effect():
    m = mk("a", medieval=True, big_crowds=True)
    assert score_market(m, {"medieval": "yes", "big_crowds": "yes"}, CARDS, TAGS).pct == 100


def test_taste_no_is_only_a_nudge():
    m = mk("a", medieval=True, ice_skating=True)
    assert score_market(m, {"medieval": "yes", "ice_skating": "no"}, CARDS, TAGS).pct == 96


def test_no_liked_tags_gives_neutral_score():
    assert score_market(mk("a"), {}, CARDS, TAGS).pct == 50


def test_haversine_berlin_munich():
    assert haversine_km((52.52, 13.405), (48.137, 11.575)) == pytest.approx(504, abs=5)


def test_rank_filters_by_radius_and_sorts():
    near = {**mk("near", medieval=True), "lat": 52.5, "lon": 13.4}
    far = {**mk("far", medieval=True, handcrafts=True), "lat": 48.1, "lon": 11.6}
    rows = rank([near, far], {"medieval": "yes"}, CARDS, TAGS, home=(52.52, 13.405), radius_km=100)
    assert [r[0]["id"] for r in rows] == ["near"]
    rows = rank([near, far], {"medieval": "yes", "handcrafts": "yes"}, CARDS, TAGS)
    assert [r[0]["id"] for r in rows] == ["far", "near"]


def test_rank_limit():
    ms = [mk(str(i), medieval=True) for i in range(20)]
    assert len(rank(ms, {"medieval": "yes"}, CARDS, TAGS, limit=5)) == 5


def test_must_haves_count_only_yes_answers():
    m = mk("a", medieval=True, handcrafts=False)  # small_cosy unknown
    s = score_market(m, {"medieval": "yes", "handcrafts": "yes", "small_cosy": "yes", "ice_skating": "maybe"},
                     CARDS, TAGS)
    assert (s.wishes_met, s.wishes_total) == (1, 3)


@pytest.mark.parametrize("pct,label", [(100, "Great match"), (70, "Great match"), (69, "Good match"),
                                       (55, "Good match"), (54, "Partial match"), (40, "Partial match"),
                                       (39, "Weak match"), (0, "Weak match")])
def test_match_labels(pct, label):
    assert match_label(pct) == label


def test_rank_default_limit_is_five():
    ms = [mk(str(i), medieval=True) for i in range(20)]
    assert len(rank(ms, {"medieval": "yes"}, CARDS, TAGS)) == 5


def test_vibe_no_is_a_strong_penalty():
    city = mk("city", medieval=True, big_city=True)
    town = mk("town", medieval=True, big_city=False)
    answers = {"medieval": "yes", "big_city": "no"}
    assert score_market(town, answers, CARDS, TAGS).pct == 100
    s = score_market(city, answers, CARDS, TAGS)
    assert s.pct == 60 and s.warnings == ["Big_City"]


def test_vibe_yes_counts_like_a_taste_card():
    city = mk("city", big_city=True)
    s = score_market(city, {"big_city": "yes"}, CARDS, TAGS)
    assert s.pct == 100 and s.matched == ["Big_City"] and s.wishes_met == 1


def test_vibe_no_does_not_penalise_unknown():
    m = mk("a", medieval=True)  # big_city unknown
    assert score_market(m, {"medieval": "yes", "big_city": "no"}, CARDS, TAGS).pct == 100