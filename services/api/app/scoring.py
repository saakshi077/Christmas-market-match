"""Matching algorithm. Pure functions, no I/O, so it's easy to test.

Rules (same as the original browser version):
  * Yes = weight 1, Maybe = 0.5, No = 0.
  * For each liked tag: market has it -> full credit, doesn't -> 0, unknown -> 30% credit.
  * Score = credit earned / credit possible.
  * Dealbreaker card answered "no": x0.6 if the market has it, x0.92 if unknown.
  * Vibe card (big city, small & cosy, medieval, alternative): Yes/Maybe count like a taste card,
    but "no" is penalised like a dealbreaker ("I don't want this kind of market"),
    only when the market is confirmed to have that vibe.
  * Taste card answered "no" but market has it: x0.96 (small nudge).
  * Confidence = share of liked tags we actually have evidence for.
"""
from dataclasses import dataclass, field
from math import asin, cos, radians, sin, sqrt

WEIGHTS = {"yes": 1.0, "maybe": 0.5, "no": 0.0}
UNKNOWN_CREDIT = 0.3
DEALBREAKER_HIT = 0.6
DEALBREAKER_UNKNOWN = 0.92
TASTE_NO_HIT = 0.96


@dataclass
class Score:
    pct: int
    confidence: float
    matched: list[str] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    wishes_total: int = 0   # cards answered "yes" (the user's must-haves)
    wishes_met: int = 0     # ... that this market is confirmed to have

    @property
    def label(self) -> str:
        return match_label(self.pct)

    @property
    def confidence_label(self) -> str:
        if self.confidence >= 0.75:
            return "high"
        if self.confidence >= 0.4:
            return "medium"
        return "low"


def score_market(market: dict, answers: dict[str, str], cards: list[dict], tags: dict) -> Score:
    num = den = 0.0
    known = liked = 0
    mult = 1.0
    s = Score(pct=0, confidence=0.0)

    for card in cards:
        tag = card["tag"]
        answer = answers.get(tag)
        if answer is None:
            continue
        value = market["tags"].get(tag)  # True / False / None (= unknown)
        label = tags[tag]["label"]

        strong_no = card["kind"] == "dealbreaker" or (card["kind"] == "vibe" and answer == "no")
        if strong_no:
            if answer == "no":
                if value is True:
                    mult *= DEALBREAKER_HIT
                    s.warnings.append(label)
                elif value is None and card["kind"] == "dealbreaker":
                    # unknown only counts for real dealbreakers (crowds, fees);
                    # a market isn't "probably medieval" just because we lack data
                    mult *= DEALBREAKER_UNKNOWN
            continue

        weight = WEIGHTS[answer]
        if answer == "yes":
            s.wishes_total += 1
            if value is True:
                s.wishes_met += 1
        if weight > 0:
            den += weight
            liked += 1
            if value is True:
                num += weight
                known += 1
                s.matched.append(label)
            elif value is False:
                known += 1
            else:
                num += weight * UNKNOWN_CREDIT
                if answer == "yes":
                    s.unknown.append(label)
        elif value is True:
            mult *= TASTE_NO_HIT
            s.warnings.append(label)

    raw = (num / den if den else 0.5) * mult
    s.pct = int(raw * 100 + 0.5)  # round half up (Python's round() is banker's rounding)
    s.confidence = known / liked if liked else 0.0
    return s


def match_label(pct: int) -> str:
    """Plain-language label shown instead of a bare percentage."""
    if pct >= 70:
        return "Great match"
    if pct >= 55:
        return "Good match"
    if pct >= 40:
        return "Partial match"
    return "Weak match"


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))


def rank(markets: list[dict], answers: dict[str, str], cards: list[dict], tags: dict,
         home: tuple[float, float] | None = None, radius_km: float | None = None,
         limit: int = 5) -> list[tuple[dict, Score, float | None]]:
    rows = []
    for m in markets:
        dist = haversine_km(home, (m["lat"], m["lon"])) if home else None
        if dist is not None and radius_km is not None and dist > radius_km:
            continue
        rows.append((m, score_market(m, answers, cards, tags), dist))
    rows.sort(key=lambda r: (-r[1].pct, -r[1].confidence, r[2] if r[2] is not None else 0))
    return rows[:limit]