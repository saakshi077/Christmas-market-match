"""Step 1 — discover Christmas markets in Germany. No API keys needed.

Free public sources:
  * Wikidata (SPARQL)   — markets with official website + coordinates
  * Wikipedia (de)      — the market list in the "Weihnachtsmarkt" article + the category
  * OpenStreetMap       — places named "Weihnachtsmarkt", "Christkindlmarkt", ... (often with website tag)
  * data/extra_sources.txt — any official market URLs you add yourself, one per line

Output: data/candidates.json
"""
import json, re, sys, time
from pathlib import Path
import requests

HEADERS = {"User-Agent": "MarketMatch/0.1 (student project; contact: you@example.com)"}
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "candidates.json"
WIKI = "https://de.wikipedia.org/w/api.php"

BUNDESLAENDER = ["Baden-Württemberg", "Bayern", "Berlin", "Brandenburg", "Bremen", "Hamburg",
                 "Hessen", "Mecklenburg-Vorpommern", "Niedersachsen", "Nordrhein-Westfalen",
                 "Rheinland-Pfalz", "Saarland", "Sachsen", "Sachsen-Anhalt", "Schleswig-Holstein", "Thüringen"]


def cand(name, **kw):
    base = {"name": name, "city": None, "state": None, "lat": None, "lon": None,
            "website": None, "wiki_title": None, "wikidata": None, "source": None}
    base.update(kw)
    return base


# ---------- Wikidata ----------
SPARQL = """
SELECT DISTINCT ?item ?itemLabel ?website ?coord ?placeLabel ?article WHERE {
  ?class rdfs:label "Weihnachtsmarkt"@de .
  ?item wdt:P31/wdt:P279* ?class ;
        wdt:P17 wd:Q183 .
  OPTIONAL { ?item wdt:P856 ?website }
  OPTIONAL { ?item wdt:P625 ?coord }
  OPTIONAL { ?item wdt:P131 ?place }
  OPTIONAL { ?article schema:about ?item ; schema:isPartOf <https://de.wikipedia.org/> }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "de,en". }
}"""


def from_wikidata():
    r = requests.get("https://query.wikidata.org/sparql", params={"query": SPARQL, "format": "json"},
                     headers=HEADERS, timeout=90)
    r.raise_for_status()
    out = []
    for b in r.json()["results"]["bindings"]:
        lat = lon = None
        if "coord" in b:  # "Point(lon lat)"
            lon, lat = map(float, re.findall(r"[-\d.]+", b["coord"]["value"])[:2])
        title = b["article"]["value"].rsplit("/", 1)[-1].replace("_", " ") if "article" in b else None
        out.append(cand(b["itemLabel"]["value"], city=b.get("placeLabel", {}).get("value"),
                        lat=lat, lon=lon, website=b.get("website", {}).get("value"),
                        wiki_title=requests.utils.unquote(title) if title else None,
                        wikidata=b["item"]["value"].rsplit("/", 1)[-1], source="wikidata"))
    return out


# ---------- Wikipedia ----------
def wiki(**params):
    params.update(format="json", formatversion=2)
    r = requests.get(WIKI, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    time.sleep(0.2)
    return r.json()


def from_wikipedia_list():
    text = wiki(action="parse", page="Weihnachtsmarkt", prop="wikitext")["parse"]["wikitext"]
    start = text.find("Liste von Weihnachtsmärkten")
    text = text[start:] if start != -1 else text
    out, state = [], None
    for line in text.splitlines():
        h = re.match(r"^=+\s*(.+?)\s*=+\s*$", line)
        if h:
            t = h.group(1)
            if t in ("Österreich", "Schweiz", "Frankreich", "Weblinks", "Einzelnachweise", "Literatur"):
                break
            if t in BUNDESLAENDER:
                state = t
            continue
        if not state or not line.startswith("*"):
            continue
        links = re.findall(r"\[\[([^\]|#]+)(?:\|([^\]]+))?\]\]", line)
        urls = re.findall(r"\[(https?://\S+)", line)
        plain = re.sub(r"\[\[(?:[^\]|]+\|)?([^\]]+)\]\]", r"\1", line.lstrip("* ")).strip()
        market = [l for l in links if re.search(r"markt|weihnacht|advent|christkind", l[0], re.I)]
        city = links[0][0] if links and not market[:1] == links[:1] else None
        out.append(cand((market[0][1] or market[0][0]) if market else plain[:100], city=city, state=state,
                        wiki_title=market[0][0] if market else None,
                        website=urls[0] if urls else None, source="wikipedia-list"))
    return out


def from_wikipedia_category(cat="Kategorie:Weihnachtsmarkt in Deutschland", depth=0):
    out, cont = [], {}
    while True:
        d = wiki(action="query", list="categorymembers", cmtitle=cat, cmlimit=500, **cont)
        for m in d["query"]["categorymembers"]:
            if m["ns"] == 0:
                out.append(cand(m["title"], wiki_title=m["title"], source="wikipedia-category"))
            elif m["ns"] == 14 and depth < 2:
                out += from_wikipedia_category(m["title"], depth + 1)
        if "continue" not in d:
            return out
        cont = {"cmcontinue": d["continue"]["cmcontinue"]}


# ---------- OpenStreetMap ----------
OVERPASS = """
[out:json][timeout:180];
area["ISO3166-1"="DE"][admin_level=2]->.de;
nwr["name"~"Weihnachtsmarkt|Christkindl|Adventsmarkt|Wintermarkt|Weihnachtsdorf|Striezelmarkt",i](area.de);
out center tags;
"""


def from_osm():
    r = requests.post("https://overpass-api.de/api/interpreter", data={"data": OVERPASS}, headers=HEADERS, timeout=200)
    r.raise_for_status()
    out = []
    for e in r.json()["elements"]:
        t = e.get("tags", {})
        lat = e.get("lat") or e.get("center", {}).get("lat")
        lon = e.get("lon") or e.get("center", {}).get("lon")
        out.append(cand(t.get("name"), city=t.get("addr:city"), lat=lat, lon=lon,
                        website=t.get("website") or t.get("contact:website") or t.get("url"),
                        source="openstreetmap"))
    return out


def from_extra():
    f = ROOT / "data" / "extra_sources.txt"
    if not f.exists():
        return []
    return [cand(None, website=u, source="manual") for u in f.read_text(encoding="utf-8").split() if u.startswith("http")]


# ---------- merge ----------
def norm(s):
    s = (s or "").lower().translate(str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "ss"}))
    return re.sub(r"[^a-z0-9]", "", s)


def merge(cands):
    """Merge duplicates: same website, same wiki article, or same name+city."""
    merged, index = [], {}
    for c in cands:
        keys = [k for k in (
            "w:" + norm(re.sub(r"^https?://(www\.)?", "", c["website"] or "").split("/")[0]) if c["website"] else None,
            "t:" + norm(c["wiki_title"]) if c["wiki_title"] else None,
            "n:" + norm(c["name"]) + norm(c["city"]) if c["name"] else None) if k]
        hit = next((index[k] for k in keys if k in index), None)
        if hit is None:
            hit = dict(c, source=[c["source"]])
            merged.append(hit)
        else:
            for f, v in c.items():
                if f == "source":
                    hit["source"] = sorted(set(hit["source"] + [v]))
                elif not hit.get(f) and v:
                    hit[f] = v
        for k in keys:
            index[k] = hit
    return merged


def main():
    all_c = []
    for fn in (from_wikidata, from_wikipedia_list, from_wikipedia_category, from_osm, from_extra):
        try:
            got = [c for c in fn() if c["name"] or c["website"]]
            print(f"{fn.__name__:28s} {len(got):5d}")
            all_c += got
        except Exception as e:
            print(f"{fn.__name__} failed: {e}", file=sys.stderr)
    merged = merge(all_c)
    OUT.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    with_site = sum(1 for c in merged if c["website"])
    print(f"\n{len(merged)} unique candidates ({with_site} with an official website) -> {OUT}")


if __name__ == "__main__":
    main()
