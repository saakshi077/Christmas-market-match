"""Keyword rules that turn web-page text into experience tags. Free, fast, no AI.

Each tag has STRONG patterns (one hit is enough) and WEAK patterns (need 2+ hits).
NEGATIVE patterns set the tag to False (e.g. "Eintritt frei" -> no entry fee).
Tune these lists as you look at real results; that's the main lever for quality.
"""
import re

RULES = {
    "lights":            {"strong": [r"lichterglanz", r"beleuchtung", r"illuminat", r"lichtinstallation", r"lichterketten?", r"festive lights"],
                          "weak":   [r"\blichter\b", r"leuchte", r"\blights?\b"]},
    "ferris_wheel":      {"strong": [r"riesenrad", r"ferris wheel"]},
    "nativity":          {"strong": [r"krippe\b", r"krippen", r"nativity", r"weihnachtskrippe"]},
    "historic_square":   {"strong": [r"historische[nr]? (altstadt|marktplatz|kulisse)", r"vor dem (historischen )?rathaus", r"old town square"],
                          "weak":   [r"altstadt", r"marktplatz", r"rathaus", r"fachwerk", r"historisch"]},
    "castle_setting":    {"strong": [r"\bschloss", r"\bburghof", r"burgweihnacht", r"\bauf der burg", r"castle", r"palace"]},
    "cathedral_setting": {"strong": [r"\bdom(platz|vorplatz)?\b", r"kathedrale", r"\bm(ü|ue)nster(platz)?\b", r"cathedral"]},
    "nature_setting":    {"strong": [r"schlucht", r"waldweihnacht", r"im wald\b", r"naturkulisse", r"\bforest\b", r"\bgorge\b"]},
    "waterside":         {"strong": [r"\bufer", r"hafen", r"promenade", r"\bkahn", r"schiff", r"harbou?r", r"riverside"],
                          "weak":   [r"\brhein\b", r"\belbe\b", r"\bam main\b", r"\bweser\b", r"\bspree\b", r"fluss", r"kanal", r"\bam see\b"]},
    "gluehwein":         {"strong": [r"gl(ü|ue)hwein", r"mulled wine", r"feuerzangenbowle", r"\bpunsch"]},
    "regional_food":     {"strong": [r"regionale[n]? (spezialit|k(ü|ue)che|produkte)", r"spezialit(ä|ae)t", r"printen", r"thüringer bratwurst",
                                     r"schneeball", r"bethm(ä|ae)nnchen", r"flammkuchen", r"reibekuchen", r"schupfnudeln", r"local specialit"],
                          "weak":   [r"bratwurst", r"regional", r"traditionell"]},
    "sweet_treats":      {"strong": [r"lebkuchen", r"\bstollen", r"gebrannte mandeln", r"marzipan", r"gingerbread"],
                          "weak":   [r"cr(ê|e)pes?", r"waffel", r"zuckerwatte", r"schokofr(ü|ue)chte", r"s(ü|ue)(ß|ss)"]},
    "vegan_options":     {"strong": [r"\bvegan", r"\bbio-?(stand|st(ä|ae)nde|produkte|glühwein|lebensmittel)", r"(ö|oe)kologisch"],
                          "weak":   [r"vegetarisch", r"nachhaltig"]},
    "handcrafts":        {"strong": [r"kunsthandwerk", r"handgemacht", r"handgefertigt", r"handmade", r"artisan", r"handwerker"],
                          "weak":   [r"handwerk", r"unikat", r"craft"]},
    "woodcraft":         {"strong": [r"erzgebirg", r"holzkunst", r"nussknacker", r"r(ä|ae)uchermann", r"schwibbogen", r"weihnachtspyramide", r"wooden ornament"],
                          "weak":   [r"\bholz", r"geschnitzt", r"drechsl"]},
    "design_gifts":      {"strong": [r"designmarkt", r"designer(innen)?\b", r"upcycling", r"\bindie"],
                          "weak":   [r"\bdesign", r"kreativ", r"label"]},
    "ice_skating":       {"strong": [r"eisbahn", r"schlittschuh", r"eislauf", r"eisstock", r"ice rink", r"ice skating"]},
    "kids_rides":        {"strong": [r"karussell", r"kinderkarussell", r"fahrgesch(ä|ae)ft", r"kinderland", r"m(ä|ae)rchenwald", r"kinderweihnacht", r"carousel"],
                          "weak":   [r"\bkinder", r"famili"]},
    "workshops":         {"strong": [r"workshop", r"bastel", r"mitmach", r"schauwerkstatt", r"vorf(ü|ue)hrung", r"live-?handwerk"],
                          "weak":   [r"zuschauen", r"selber machen", r"kurs"]},
    "live_music":        {"strong": [r"b(ü|ue)hnenprogramm", r"live-?musik", r"konzert", r"live music", r"\bchor\b", r"ch(ö|oe)re", r"posaunen"],
                          "weak":   [r"b(ü|ue)hne", r"musik", r"\bstage\b", r"\bband\b"]},
    "special_event":     {"strong": [r"umzug", r"parade", r"prozession", r"fackel", r"christkind(-| )?(prolog|er(ö|oe)ffnung)", r"bergparade",
                                     r"stollenfest", r"fliegende[rn]? weihnachtsmann", r"feuerwerk"],
                          "weak":   [r"er(ö|oe)ffnung", r"christkind", r"highlight"]},
    "medieval":          {"strong": [r"mittelalter", r"medieval", r"gaukler", r"ritter"]},
    "small_cosy":        {"strong": [r"gem(ü|ue)tlich", r"beschaulich", r"idyllisch", r"\bcosy\b|\bcozy\b"],
                          "weak":   [r"\bdorf", r"\bklein", r"famili(ä|ae)r", r"romantisch"]},
    "alternative":       {"strong": [r"alternativ", r"\bqueer", r"pink christmas", r"lgbt", r"winter ?pride", r"rosa weihnacht"]},
    "big_crowds":        {"strong": [r"\d[\d.,]*\s*(millionen|mio\.?)\s*(besucher|g(ä|ae)ste)", r"besucherandrang", r"gr(ö|oe)(ß|ss)te[nr]? weihnachtsm(ä|ae)rkte?",
                                     r"million visitors"]},
    "entry_fee":         {"strong": [r"eintritt(spreis)?\s*(:|von|kostet|betr(ä|ae)gt)?\s*\d", r"\d+[,.]?\d*\s*(€|euro)\s*eintritt", r"admission fee"],
                          "negative": [r"eintritt (ist )?(frei|kostenlos)", r"freier eintritt", r"free (entry|admission)"]},
}

COMPILED = {tag: {k: [re.compile(p, re.I) for p in pats] for k, pats in r.items()} for tag, r in RULES.items()}

BIG_CITIES = {"Berlin", "Hamburg", "München", "Köln", "Frankfurt am Main", "Stuttgart", "Düsseldorf", "Leipzig",
              "Dortmund", "Essen", "Bremen", "Dresden", "Hannover", "Nürnberg"}


def _sentence(text, m, width=110):
    s = max(0, m.start() - width // 2)
    return ("…" if s else "") + text[s:m.end() + width // 2].strip() + "…"


def tag_text(pages):
    """pages: [(url, text)] -> (tags {tag: True/False}, evidence {tag: {evidence, source}})"""
    tags, evidence = {}, {}
    for tag, r in COMPILED.items():
        weak_hits, neg = [], None
        for url, text in pages:
            for p in r.get("negative", []):
                m = p.search(text)
                if m and not neg:
                    neg = {"evidence": _sentence(text, m), "source": url}
            for p in r.get("strong", []):
                m = p.search(text)
                if m and tag not in tags:
                    tags[tag] = True
                    evidence[tag] = {"evidence": _sentence(text, m), "source": url}
            for p in r.get("weak", []):
                for m in p.finditer(text):
                    weak_hits.append({"evidence": _sentence(text, m), "source": url})
        if tag not in tags and len(weak_hits) >= 2:
            tags[tag] = True
            evidence[tag] = weak_hits[0]
        if neg and tag not in tags:
            tags[tag] = False
            evidence[tag] = neg
    return tags, evidence


MONTHS = r"(november|dezember|januar|nov\.?|dez\.?|jan\.?)"
DATE_RANGE = re.compile(r"(\d{1,2}\.\s*" + MONTHS + r"?\s*(20\d\d)?\s*(bis|–|-|—)\s*\d{1,2}\.\s*" + MONTHS + r"\s*(2026|2027)?)", re.I)


def find_dates(text):
    """Return the first date range that mentions the 2026 season, as written on the page."""
    for m in DATE_RANGE.finditer(text):
        around = text[max(0, m.start() - 60): m.end() + 20]
        if "2026" in around or "2027" in m.group(0):
            return re.sub(r"\s+", " ", m.group(0)).strip()
    return None
