# 🎄 MarketMatch

**Find your kind of Christmas market.** Swipe through experiences you'd enjoy (medieval markets, ice skating, handmade crafts, castle settings…) and get matched to real German Christmas markets, with 2026 dates, opening hours and the reasons behind every match.

**▶ Live app: [saakshi077.github.io/Christmas-market-match](https://saakshi077.github.io/Christmas-market-match/)**

![CI](https://github.com/saakshi077/Christmas-market-match/actions/workflows/ci.yml/badge.svg)
![Deploy](https://github.com/saakshi077/Christmas-market-match/actions/workflows/deploy-pages.yml/badge.svg)

<!-- Tip: add a screenshot here, e.g. docs/screenshot.png, with: ![MarketMatch screenshot](docs/screenshot.png) -->

---

## Contents

- [The idea](#the-idea)
- [Features](#features)
- [How the matching works](#how-the-matching-works)
- [The data](#the-data)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Running it](#running-it)
- [Testing and CI/CD](#testing-and-cicd)
- [Tech stack](#tech-stack)
- [Limitations](#limitations)
- [Roadmap](#roadmap)

---

## The idea

Most Christmas market guides are lists: "the 10 best markets in Germany". But people look for very different things. Some want a cosy village with handmade crafts; others want a big-city buzz with an ice rink and a Ferris wheel.

MarketMatch flips the question. Instead of picking a city first, you answer **"what would you enjoy?"**, one card at a time, and the app finds the markets that fit.

## Features

- **Swipe on experiences, not markets:** 10 cards per round, picked at random from 16 (castles, forests, medieval markets, ice skating, cosy villages…), and the two dealbreaker questions are always asked. "Swipe again" gives a new mix. Answer Yes, Maybe or No by button, swipe or arrow keys, with undo.
- **Strong "No" where it matters:** saying No to crowds or entry fees, or to the kind of market (big city, small & cosy, medieval, alternative), actively steers you away from markets that have it.
- **Explained results:** your top 5 matches ("See all suggestions" shows 10), each with a plain label ("Great match", "Good match"…), how many of your must-haves it has ("Has 5 of your 6 must-haves"), a confidence level and the reasons: ✓ confirmed, ? no evidence yet, ✕ something you said no to.
- **2026 information:** dates, opening hours, warnings (e.g. "sold out", "cash only") and a link to the official website.
- **Distance filter:** pick a starting city and a radius to see only markets you can reach.
- **Two ways to run it:** a standalone web page (hosted on GitHub Pages), or a multi-service version with a FastAPI backend and containers.

## How the matching works

The score is **calculated by a transparent algorithm**, not guessed. The same rules are implemented in JavaScript (standalone app) and Python (API). The two versions were checked against each other on 8,400 random cases, with zero differences.

| Your answer | Market has it | Market doesn't have it | Unknown (no evidence) |
|---|---|---|---|
| **Yes** (weight 1) | full credit | no credit | 30% credit |
| **Maybe** (weight 0.5) | full credit | no credit | 30% credit |
| **No** on a normal card | small nudge down (×0.96) | – | – |
| **No** on a vibe card (big city, small & cosy, medieval, alternative) | strong penalty (×0.6) | – | – |
| **No** on a dealbreaker (crowds, entry fee) | strong penalty (×0.6) | – | small penalty (×0.92) |

**Score** = credit earned ÷ credit possible, times any penalties.
**Confidence** = the share of the things you liked that we actually have evidence for.

**How results are shown:** a bare percentage turned out to be misleading. Even a clearly best match often scores around 70%, because no market has everything someone likes. So the app leads with a label and a must-have count, and keeps the percentage as a detail:

| Score | Label |
|---|---|
| 70–100 | Great match |
| 55–69 | Good match |
| 40–54 | Partial match |
| 0–39 | Weak match |

**Why only 16 cards:** the first version had 26. Testing showed that cards like Glühwein or handmade crafts didn't help: almost every market has them, so they add the same points everywhere and make results look alike. Only experiences that separate markets get a card; all other tags stay in the data.

**Why unknown isn't the same as "no":** a small village market with a sparse website shouldn't lose just because nobody wrote down that it has Glühwein. Missing information gets partial credit and lowers the confidence level instead.

## The data

`data/markets.json` holds **42 German Christmas markets**: famous ones (Nuremberg, Dresden, Cologne, Munich…), smaller ones (Rothenburg, Gengenbach, Quedlinburg, Seiffen…) and alternative ones (Tollwood, Pink Christmas, Santa Pauli).

Each market has:

| Field | Example |
|---|---|
| Location | name, city, state, coordinates |
| `dates_2026`, `hours` | "24 Nov – 23 Dec 2026", "Daily 11–21, Fri–Sat until 22" |
| `tags` | `{"medieval": true, "big_crowds": false, …}` (missing = unknown) |
| `note`, `status` | warnings, and whether the 2026 dates are confirmed |
| `sources` | the web pages the information came from |

**How it was collected:** an automated pipeline first gathered candidates from public sources (Wikidata, Wikipedia, OpenStreetMap) and the markets' own websites. The final dataset was then researched and checked against 2026 sources (official sites, city tourism pages, event listings), because encyclopedia pages often describe past seasons. Tags are only set when a source supports them.

`data/taxonomy.json` defines the 26 experience tags and the 16 swipe cards (each card is `taste`, `vibe` or `dealbreaker`).

## Architecture

MarketMatch runs in two modes, built from the same code and data.

**1. Standalone (what's live on GitHub Pages)**

```mermaid
flowchart LR
    D[data/markets.json<br/>data/taxonomy.json] --> B[app/build.py]
    T[app/template.html] --> B
    B --> I[index.html<br/>data + matching built in]
    I --> GP[GitHub Pages]
    GP --> U((Browser))
```

`build.py` bakes the data into a single HTML page. No server needed: the matching runs in the browser.

**2. Platform (API + containers)**

```mermaid
flowchart LR
    U((Browser)) -->|:8080| F["frontend<br/>nginx (non-root)<br/>serves the swipe UI"]
    F -->|/api/*| A["api<br/>FastAPI<br/>/match /cards /markets<br/>/health /ready"]
    A --> D[(markets.json<br/>taxonomy.json)]
```

The same page, without data baked in, loads everything from the API. nginx forwards `/api` to the API service; where the API lives is set by an environment variable (`API_UPSTREAM`), so the same image works in Docker Compose and Kubernetes.

**Data pipeline (optional)**

```mermaid
flowchart LR
    W[Wikidata] --> DI[pipeline/discover.py]
    WP[Wikipedia] --> DI
    O[OpenStreetMap] --> DI
    DI --> C[candidates.json]
    C --> E[pipeline/enrich.py<br/>crawl official sites<br/>keyword rules]
    E --> M[markets.json]
```

## Project structure

```
├── app/
│   ├── template.html        # the swipe app (works standalone or against the API)
│   └── build.py             # bakes data into index.html for static hosting
├── data/
│   ├── markets.json         # 42 markets with 2026 data
│   └── taxonomy.json        # experience tags + swipe cards
├── services/
│   ├── api/                 # FastAPI service
│   │   ├── app/             # main.py, scoring.py, schemas.py, data.py
│   │   ├── tests/           # scoring, API and data-quality tests
│   │   └── Dockerfile
│   └── frontend/            # nginx image serving the UI + proxying /api
├── pipeline/                # data collection: discover.py, enrich.py, rules.py
├── docker-compose.yml       # runs api + frontend locally
└── .github/workflows/
    ├── ci.yml               # tests → build images → smoke test
    └── deploy-pages.yml     # build → publish to GitHub Pages
```

## Running it

### Option A: the standalone app (just Python)

```bash
python app/build.py
# then open app/index.html in your browser
```

### Option B: the API on its own

```bash
cd services/api
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open **http://localhost:8000**, which redirects to the interactive API docs. Example request:

```bash
curl -X POST localhost:8000/match -H "Content-Type: application/json" -d '{
  "answers": {"medieval": "yes", "castle_setting": "yes", "small_cosy": "yes", "big_crowds": "no"},
  "home": {"lat": 52.52, "lon": 13.405},
  "radius_km": 400,
  "limit": 5
}'
```

| Endpoint | Purpose |
|---|---|
| `POST /match` | answers (+ optional location/radius) → top 5 markets (set `limit` for more) with score, label, must-haves met, confidence, reasons |
| `GET /cards` | the swipe cards and tag labels |
| `GET /markets`, `GET /markets/{id}` | market data |
| `GET /health` | liveness: the process is up |
| `GET /ready` | readiness: data is loaded and valid |

### Option C: the full platform with Docker Compose

Requires Docker Desktop.

```bash
docker compose up --build
```

- App: **http://localhost:8080**
- API docs: **http://localhost:8000/docs**

Stop with `Ctrl+C`, clean up with `docker compose down`.

### Updating the data (optional)

```bash
pip install -r requirements.txt
python pipeline/discover.py           # find candidates
python pipeline/enrich.py --limit 50  # crawl official sites and tag them
python app/build.py
```

The crawler respects robots.txt, waits between requests and needs no API keys. Its keyword tagging is rough; see [Limitations](#limitations).

## Testing and CI/CD

**38 tests** in `services/api/tests/`:

- **Scoring:** every rule from the tables above (partial credit, dealbreakers, labels, must-have counts, rounding, distance filter)
- **API contract:** endpoints, status codes, input validation (unknown tags, bad answers and invalid coordinates are rejected with `422`)
- **Data quality:** unknown tags, duplicate IDs and coordinates outside Germany fail the build

The API also validates its data at startup: if `markets.json` is broken, `/ready` returns `503`, so an orchestrator like Kubernetes keeps serving the previous working version.

```bash
cd services/api && pytest -v
```

**GitHub Actions:**

| Workflow | On every push to `main` |
|---|---|
| `ci.yml` | run tests → build both Docker images → start the API image and smoke-test `/ready` and `/match` |
| `deploy-pages.yml` | build the standalone page → publish to GitHub Pages |

## Tech stack

| Area | Tools |
|---|---|
| Frontend | HTML, CSS, vanilla JavaScript (no framework, no build step) |
| Backend | Python 3.12, FastAPI, Pydantic, Uvicorn |
| Testing | pytest, FastAPI TestClient |
| Containers | Docker (non-root images), Docker Compose, nginx |
| CI/CD | GitHub Actions, GitHub Pages |
| Data | Wikidata SPARQL, Wikipedia API, OpenStreetMap (Overpass, Nominatim), BeautifulSoup |

## Limitations

- **Germany only, 42 markets.** The data model has no country-specific parts, so more markets and countries can be added without code changes.
- **Distances are straight lines,** not travel times.
- **Some opening hours are from 2025** and are marked as such; a few markets have unconfirmed 2026 dates.
- **The automated keyword tagger is rough:** it can mistake history sections for current features. The published dataset was therefore checked manually against 2026 sources.

## Roadmap

- [x] Swipe app with transparent matching
- [x] 2026 market data with sources
- [x] FastAPI service with tests and input validation
- [x] Docker images, Docker Compose, CI pipeline
- [x] Automatic deployment to GitHub Pages
- [ ] Kubernetes: Helm chart, Argo CD (GitOps) with dev/prod environments
- [ ] Scraper as a scheduled Kubernetes CronJob writing to a database
- [ ] Monitoring: Prometheus metrics, Grafana dashboard, alerting
- [ ] Observability: OpenTelemetry traces and Loki logs
- [ ] "When are you going?" filter, using the 2026 dates
- [ ] Neighbouring countries (Austria, Netherlands, Belgium, France…)

---

Built by [Saakshi](https://github.com/saakshi077).