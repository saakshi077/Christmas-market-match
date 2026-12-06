from typing import Literal

from pydantic import BaseModel, Field

Answer = Literal["yes", "maybe", "no"]


class Location(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class MatchRequest(BaseModel):
    answers: dict[str, Answer] = Field(description="tag id -> yes / maybe / no")
    home: Location | None = None
    radius_km: float | None = Field(default=None, gt=0, le=2000)
    limit: int = Field(default=5, ge=1, le=50)

    model_config = {"json_schema_extra": {"example": {
        "answers": {"medieval": "yes", "castle_setting": "yes", "small_cosy": "yes", "big_crowds": "no"},
        "home": {"lat": 52.52, "lon": 13.405}, "radius_km": 400, "limit": 5}}}


class MarketSummary(BaseModel):
    id: str
    name: str
    city: str | None = None
    state: str | None = None
    lat: float
    lon: float
    blurb: str | None = None
    dates_2026: str | None = None
    hours: str | None = None
    website: str | None = None
    note: str | None = None
    status: str | None = None


class Market(MarketSummary):
    tags: dict[str, bool]
    sources: list[str] = []


class MatchResult(BaseModel):
    market: MarketSummary
    score: int = Field(description="0-100, computed by the matching algorithm")
    label: Literal["Great match", "Good match", "Partial match", "Weak match"]
    wishes_met: int = Field(description="how many of the user's Yes answers this market is confirmed to have")
    wishes_total: int = Field(description="how many cards the user answered Yes")
    confidence: float
    confidence_label: Literal["high", "medium", "low"]
    distance_km: float | None
    matched: list[str]
    unknown: list[str]
    warnings: list[str]


class MatchResponse(BaseModel):
    results: list[MatchResult]
    total_considered: int