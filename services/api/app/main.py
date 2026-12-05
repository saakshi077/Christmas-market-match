"""MarketMatch API.

GET  /health            liveness probe (process is up)
GET  /ready             readiness probe (data loaded and valid)
GET  /cards             swipe cards + tag labels
GET  /markets           all markets (summary)
GET  /markets/{id}      one market with tags + sources
POST /match             answers -> ranked markets
"""
import logging
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from .data import get_dataset
from .schemas import Market, MarketSummary, MatchRequest, MatchResponse, MatchResult
from .scoring import rank

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"),
                    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}')
log = logging.getLogger("marketmatch.api")

app = FastAPI(title="MarketMatch API", version="0.1.0",
              description="Match people to German Christmas markets based on the experiences they like.")

origins = [o for o in os.environ.get("CORS_ORIGINS", "").split(",") if o]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["*"])


@app.get("/", include_in_schema=False)
def root():
    """Opening the API in a browser lands on the interactive docs."""
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["ops"])
def health():
    return {"status": "ok"}


@app.get("/ready", tags=["ops"])
def ready():
    try:
        ds = get_dataset()
    except Exception as e:  # broken data -> not ready, Kubernetes keeps old pods serving
        log.error("dataset not ready: %s", e)
        raise HTTPException(status_code=503, detail="data not loaded")
    return {"status": "ready", "markets": len(ds.markets)}


@app.get("/cards", tags=["matching"])
def cards():
    ds = get_dataset()
    return {"cards": ds.cards, "tags": ds.tags}


@app.get("/markets", response_model=list[MarketSummary], tags=["markets"])
def list_markets():
    return get_dataset().markets


@app.get("/markets/{market_id}", response_model=Market, tags=["markets"])
def get_market(market_id: str):
    m = get_dataset().market(market_id)
    if not m:
        raise HTTPException(status_code=404, detail="market not found")
    return m


@app.post("/match", response_model=MatchResponse, tags=["matching"])
def match(req: MatchRequest):
    ds = get_dataset()
    unknown = set(req.answers) - set(ds.tags)
    if unknown:
        raise HTTPException(status_code=422, detail=f"unknown tags: {sorted(unknown)}")
    home = (req.home.lat, req.home.lon) if req.home else None
    rows = rank(ds.markets, req.answers, ds.cards, ds.tags, home=home,
                radius_km=req.radius_km if home else None, limit=req.limit)
    log.info("match answers=%d home=%s results=%d", len(req.answers), bool(home), len(rows))
    return MatchResponse(
        total_considered=len(ds.markets),
        results=[MatchResult(market=m, score=s.pct, label=s.label,
                             wishes_met=s.wishes_met, wishes_total=s.wishes_total,
                             confidence=round(s.confidence, 2),
                             confidence_label=s.confidence_label,
                             distance_km=round(d, 1) if d is not None else None,
                             matched=s.matched, unknown=s.unknown, warnings=s.warnings)
                 for m, s, d in rows])