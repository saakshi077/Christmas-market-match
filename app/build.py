"""Step 3 — build the app: inline taxonomy + market data into one HTML file.

Uses data/markets.json (pipeline output) if it exists, otherwise the curated seed.
Usage: python app/build.py   ->  app/index.html (open it in a browser)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
data = ROOT / "data"
markets_file = data / "markets.json"
try:
    markets = json.loads(markets_file.read_text(encoding="utf-8"))
    assert markets["markets"]
except Exception:
    markets_file = data / "markets.seed.json"
    markets = json.loads(markets_file.read_text(encoding="utf-8"))
taxonomy = json.loads((data / "taxonomy.json").read_text(encoding="utf-8"))

label = (f"Data: {len(markets['markets'])} markets from the scraping pipeline."
         if markets_file.name == "markets.json"
         else f"Starter data: {len(markets['markets'])} hand-curated German markets, not yet verified for 2026.")

def js(obj):  # safe to embed inside <script>
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")

html = (ROOT / "app" / "template.html").read_text(encoding="utf-8")
html = (html.replace("/*__TAXONOMY__*/null", js(taxonomy))
            .replace("/*__MARKETS__*/null", js(markets))
            .replace('/*__DATA_LABEL__*/""', js(label)))
(ROOT / "app" / "index.html").write_text(html, encoding="utf-8")
print(f"Built app/index.html with {markets_file.name} ({len(markets['markets'])} markets)")
