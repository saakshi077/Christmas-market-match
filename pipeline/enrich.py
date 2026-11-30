"""Step 2 — visit each market's real website + Wikipedia page and tag it. No API keys.

For every candidate:
  1. Crawl the official website politely: homepage + up to 6 relevant sub-pages
     (Programm, Angebot, Stände, Öffnungszeiten, ...). robots.txt is respected.
  2. Add the Wikipedia article text if there is one.
  3. Tag experiences with German + English keyword rules (pipeline/rules.py).
     Every tag keeps the sentence it was found in + the URL, as evidence.
  4. Find 2026 dates, and coordinates (Wikipedia/Wikidata/OSM, else OpenStreetMap Nominatim).

Output: data/markets.json   Usage: python pipeline/enrich.py [--limit 200]
"""
import argparse, json, re, sys, time
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib import robotparser
import requests
from bs4 import BeautifulSoup
from rules import tag_text, find_dates, BIG_CITIES

ROOT = Path(__file__).resolve().parent.parent
HEADERS = {"User-Agent": "MarketMatch/0.1 (student project; contact: you@example.com)"}
WIKI = "https://de.wikipedia.org/w/api.php"
SUBPAGE_HINT = re.compile(r"programm|angebot|st(ä|ae)nde|aussteller|h(ü|ue)tten|(ö|oe)ffnungs|info|about|(ü|ue)ber|"
                          r"highlights|kulinari|essen|kinder|b(ü|ue)hne|eisbahn|veranstalt", re.I)
_robots = {}


def allowed(url):
    base = "{0.scheme}://{0.netloc}".format(urlparse(url))
    if base not in _robots:
        rp = robotparser.RobotFileParser()
        try:
            rp.parse(requests.get(base + "/robots.txt", headers=HEADERS, timeout=10).text.splitlines())
        except Exception:
            rp.parse([])
        _robots[base] = rp
    return _robots[base].can_fetch(HEADERS["User-Agent"], url)


def fetch(url):
    if not allowed(url):
        print(f"   robots.txt disallows {url}")
        return None
    time.sleep(1.0)  # be polite: one request per second
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        if r.ok and "html" in r.headers.get("content-type", ""):
            return r.text
    except Exception as e:
        print(f"   could not fetch {url}: {e}", file=sys.stderr)
    return None


def visible_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript", "svg", "form"]):
        t.decompose()
    return soup, re.sub(r"\s+", " ", soup.get_text(" ")).strip()


def crawl_site(url, max_sub=6):
    pages = []
    html = fetch(url)
    if not html:
        return pages, None
    desc = BeautifulSoup(html, "html.parser").find("meta", attrs={"name": "description"})
    desc = desc.get("content", "").strip() if desc else None
    soup, text = visible_text(html)
    pages.append((url, text))
    host = urlparse(url).netloc
    subs = []
    for a in soup.find_all("a", href=True):
        link = urljoin(url, a["href"]).split("#")[0]
        if urlparse(link).netloc == host and link not in subs and link != url and \
                SUBPAGE_HINT.search(link + " " + a.get_text(" ")) and not re.search(r"\.(pdf|jpg|png|zip)$", link, re.I):
            subs.append(link)
    for link in subs[:max_sub]:
        h = fetch(link)
        if h:
            pages.append((link, visible_text(h)[1]))
    return pages, desc


def wiki_page(title):
    d = requests.get(WIKI, headers=HEADERS, timeout=30, params=dict(
        action="query", prop="extracts|coordinates|pageprops", explaintext=1, titles=title,
        redirects=1, format="json", formatversion=2)).json()
    p = d["query"]["pages"][0]
    coords = p.get("coordinates", [{}])[0]
    return (f"https://de.wikipedia.org/wiki/{title.replace(' ', '_')}", p.get("extract", ""),
            (coords["lat"], coords["lon"]) if "lat" in coords else None)


def geocode(q):
    time.sleep(1.1)  # Nominatim: max 1 request/second
    try:
        r = requests.get("https://nominatim.openstreetmap.org/search", headers=HEADERS, timeout=20,
                         params={"q": q, "format": "json", "limit": 1, "countrycodes": "de", "addressdetails": 1}).json()
    except Exception:
        return None, None
    if not r:
        return None, None
    a = r[0].get("address", {})
    return (float(r[0]["lat"]), float(r[0]["lon"])), a.get("city") or a.get("town") or a.get("village")


def slug(s):
    s = (s or "").lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:80]


def title_of(pages):
    m = re.search(r"([^|–\-]{4,80}(weihnachts|advents|christkind|winter)[^|–\-]{0,60})", pages[0][1][:400], re.I)
    return m.group(1).strip() if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--only-with-website", action="store_true", help="skip candidates without an official site")
    args = ap.parse_args()

    raw = (ROOT / "data" / "candidates.json").read_bytes()
    try:
        cands = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:  # written by an older version on Windows
        cands = json.loads(raw.decode("cp1252"))
    out_path = ROOT / "data" / "markets.json"
    try:
        done = json.loads(out_path.read_text(encoding="utf-8"))["markets"] if out_path.exists() else []
    except (ValueError, KeyError):
        print("markets.json was empty or damaged, starting fresh")
        done = []
    seen = {m["id"] for m in done}

    for c in cands:
        if len(done) >= args.limit:
            break
        if args.only_with_website and not c.get("website"):
            continue
        name = c.get("name") or c.get("website")
        print(f"-> {name}")
        pages, desc, coords = [], None, ((c["lat"], c["lon"]) if c.get("lat") else None)
        if c.get("website"):
            pages, desc = crawl_site(c["website"])
        if c.get("wiki_title"):
            try:
                wurl, wtext, wcoords = wiki_page(c["wiki_title"])
                if wtext:
                    pages.append((wurl, wtext))
                coords = coords or wcoords
            except Exception as e:
                print(f"   wikipedia error: {e}", file=sys.stderr)
        if not pages:
            print("   no pages found, skipped")
            continue

        full = " ".join(t for _, t in pages)
        if not re.search(r"weihnacht|advent|christkind|christmas", full, re.I):
            print("   doesn't look like a Christmas market, skipped")
            continue

        tags, evidence = tag_text(pages)
        city = c.get("city")
        if not coords:
            coords, gcity = geocode(f"{c.get('name') or ''} {city or ''}".strip() or c["website"])
            city = city or gcity
        if not coords:
            print("   no location, skipped")
            continue
        if city and city in BIG_CITIES:
            tags["big_city"] = True
            tags.setdefault("small_cosy", False)
            evidence["big_city"] = {"evidence": f"{city} has 500k+ inhabitants", "source": "city size"}

        name = c.get("name") or title_of(pages) or urlparse(c["website"]).netloc
        mid = slug(f"{city or ''}-{name}")
        if mid in seen:
            continue
        seen.add(mid)
        dates = find_dates(full)
        done.append({"id": mid, "name": name, "city": city, "state": c.get("state"),
                     "lat": coords[0], "lon": coords[1], "website": c.get("website"),
                     "blurb": (desc or (pages[0][1][:160] + "…")),
                     "dates_2026": dates, "tags": tags, "evidence": evidence,
                     "sources": [u for u, _ in pages], "found_via": c.get("source")})
        out_path.write_text(json.dumps({"markets": done}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"   ok: {len(tags)} tags{', dates: ' + dates if dates else ''}")
    print(f"\n{len(done)} markets in {out_path}")


if __name__ == "__main__":
    main()
