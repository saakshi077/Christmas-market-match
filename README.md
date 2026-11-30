MarketMatch

Swipe on Christmas-market experiences, get matched to real German markets.

marketmatch/
├── data/
│   ├── taxonomy.json        # 26 experience tags + the swipe cards that ask about them
│   ├── markets.seed.json    # 27 hand-curated markets so the app works on day one
│   └── extra_sources.txt    # (optional) your own URLs to scrape, one per line
├── pipeline/
│   ├── discover.py          # step 1: find markets (Wikidata, Wikipedia, OpenStreetMap)
│   ├── enrich.py            # step 2: crawl official sites + Wikipedia, tag them
│   └── rules.py             # the keyword rules (edit these to improve tagging)
└── app/
    ├── template.html        # the swipe + results UI
    └── build.py             # step 3: bakes the data into app/index.html
Quick start (no API keys, no accounts, free)

You only need Python 3.

bash
pip install -r requirements.txt

# 1. See the prototype right away with the starter data
python app/build.py                 # then open app/index.html in your browser

# 2. Find markets across Germany (takes a few minutes)
python pipeline/discover.py         # -> data/candidates.json

# 3. Visit every market's real website and tag it (about 5-10 s per market)
python pipeline/enrich.py --limit 50                         # try 50 first
python pipeline/enrich.py --limit 500 --only-with-website    # then go bigger

# 4. Rebuild the app with the scraped data
python app/build.py

enrich.py saves after every market and skips the ones it has already done, so you can stop it anytime (Ctrl+C) and continue later with a higher --limit.

Before running, change the contact email in the User-Agent line of discover.py and enrich.py. Wikipedia and OpenStreetMap ask for one.

Where the data comes from
Source	What it gives	Key needed?
Wikidata	Markets, official websites, coordinates	No
Wikipedia (de)	Market list per Bundesland, article text	No
OpenStreetMap (Overpass)	Places named Weihnachtsmarkt / Christkindlmarkt…, often with website	No
The markets' own websites	Programme, food, stalls, dates: the actual tagging evidence	No
OpenStreetMap Nominatim	Coordinates when nothing else has them	No
data/extra_sources.txt	Any official market URLs you add yourself	—

discover.py merges duplicates across sources (same website, same article, or same name + city).

How tagging works (pipeline/rules.py)

Pure keyword rules in German + English, no AI:

Strong words tag a market on one hit (e.g. "Riesenrad" → Ferris wheel, "Eisbahn" → ice skating).
Weak words need 2+ hits (e.g. "Bühne", "Musik" → live music).
Negative phrases set a tag to No (e.g. "Eintritt frei" → no entry fee).
Every tag stores the snippet it was found in and the URL, so you can check it.
No hit = unknown, never a "No".

To improve quality, open data/markets.json, look at the evidence for wrong tags, and adjust the word lists in rules.py. That's the main thing to tune.

The crawler is polite: it respects robots.txt, waits 1 second between requests, and reads at most 7 pages per market site.

How matching works (app/template.html → score())
Yes = weight 1, Maybe = 0.5, No = 0.
For each tag you liked: market has it → full credit, doesn't → 0, unknown → 30% credit.
Score = credit earned ÷ credit possible.
Dealbreaker cards (crowds, entry fee): answering No multiplies the score by 0.6 if the market has it (0.92 if unknown).
Saying No to a normal card only nudges slightly (×0.96) when a market has it.
Confidence = how many of your liked tags we actually have evidence for (High / Medium / Low).
Optional starting city + radius filters by straight-line distance.

The numbers are calculated by this code. An LLM could later explain a result in natural language, but it should never invent the score.

Ideas for next steps
Run the pipeline on 100+ markets and check the extracted tags against a few you know.
Show dates_2026 in the app and hide markets that have closed.
Replace straight-line distance with train travel time.
Extra countries later: add a country field and a discovery source per country. The tags stay the same.