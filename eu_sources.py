"""Shared source configurations and localized discovery hints.
Source research is not an executable access grant or a valuation decision.
No HTTP calls, request fan-out, automatic enablement or historic acquisition.
"""
import json
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

CONFIG = Path(__file__).with_name("data") / "eu_source_config.json"

def _host(url):
    host = urlsplit(url).hostname or ""
    return host.lower().removeprefix("www.")

@lru_cache(maxsize=1)
def load():
    doc = json.loads(CONFIG.read_text(encoding="utf-8"))
    roster = json.loads(CONFIG.with_name("eu_source_roster.json").read_text(encoding="utf-8"))
    rows = doc["sources"]
    index = {r["source_id"]:r for r in rows}
    expected = {r["id"]:r for r in roster["sources"]}
    if (doc["schema"] != "eu-source-config-v1" or len(index)!=len(rows)
            or set(index)!=set(expected)):
        raise ValueError("Source profile coverage does not match frozen roster")
    hosts = {}
    for key,r in index.items():
        if (r["country"]!=expected[key]["country"] or r["family"]!=expected[key]["family"]
                or r["coverage_in_scope"] is not True or r["enabled"] is not False
                or r["operational_ordering_qualified"] is not False):
            raise ValueError("Research must not change source identity or authorize polling")
        host = _host(r["reference_url"])
        hosts.setdefault(host,set()).add(key)
        for group,words in r["keyword_groups"].items():
            if not isinstance(words,list) or any(not isinstance(w,str) or not w.strip() for w in words):
                raise ValueError("Invalid source vocabulary")
    return index,{h:next(iter(keys)) for h,keys in hosts.items() if len(keys)==1}

def profile(source):
    index, hosts = load()
    if not isinstance(source,str):
        return None
    if source in index:
        return index[source]
    key = hosts.get(source.lower().removeprefix("www."))
    return index.get(key)

def listing_source(listing):
    # Existing discovery identity is authoritative. Never change identity namespaces.
    try:
        parts=json.loads(listing)
    except (ValueError,TypeError):
        return None
    if isinstance(parts,list) and len(parts)==3 and isinstance(parts[0],str):
        return parts[0]
    return None

def plan():
    """Every source remains visible; candidate links are not automatic requests."""
    index,_=load()
    return [dict(source_id=k,country=r["country"],family=r["family"],
        reference_url=r["reference_url"],search_references=r["search_references"],
        newest_method=r["newest_method"],method_hold=r["method_hold"],
        research_status=r["research_status"],currency_hint=r["currency_hint"],
        keyword_groups=r["keyword_groups"], coverage_in_scope=True,
        collector_config=dict(mode="newest_overlap",start_from_head=True,qualified=False,
                              proof="Research profile; executable ordering qualification pending"),
        enabled=False) for k,r in sorted(index.items())]

# Explicit, conservative semantic aliases from the supplied research vocabulary.
# Mixed lists and ambiguous words (e.g. "PC", "Suche", "VB", "working") do not
# become exclusions or condition assertions. Exact text matches remain hints.
_ALIASES = {
    ("component","gpu"): "grafična kartica|grafička kartica|grafická karta|grafikkarte|graphics card|scheda video|tarjeta gráfica|placa gráfica|carte graphique|karta graficzna|grafikkort|näytönohjain|videokaart|grafische kaart|videokarte|videokártya|vaizdo plokštė|видеокарта|κάρτα γραφικών|placă video",
    ("component","cpu"): "procesor|prozessor|processor|processore|procesador|processador|processeur|processzor|prosessori|protsessor|procesorius|procesors|процесор|επεξεργαστής",
    ("component","motherboard"): "matična plošča|matična ploča|základní deska|základná doska|mainboard|motherboard|scheda madre|placa base|carte mère|płyta główna|moderkort|bundkort|emolevy|emaplaat|moederbord|alaplap|pamatplate|motininė plokštė|дънна платка|μητρική|placă de bază",
    ("component","ram"): "pomnilnik|arbeitsspeicher|memoria ram|memória ram|mémoire ram|mémoire vive|pamięć ram|werkgeheugen|ram geheugen|ram pamet|ram памет|memorie ram|μνήμη ram|operatyvioji atmintis|operatīvā atmiņa",
    ("component","psu"): "napajalnik|netzteil|power supply|alimentatore|fuente de alimentación|fonte de alimentação|zasilacz|nätaggregat|strømforsyning|virtalähde|toiteplokk|barošanas bloks|maitinimo blokas|tápegység|захранване|τροφοδοτικό",
    ("component","cooler"): "chladič|hladilnik|hladnjak|kühler|dissipatore|disipador|dissipador|ventirad|computerkoeler|kylare|køler|jäähdytys|jahuti|dzesētājs|aušintuvas|ψύκτρα",
    ("offer","desktop"): "namizni računalnik|gaming računalnik|stolno računalo|gaming računalo|stolní počítač|stolný počítač|pc sestava|pc zostava|herní pc|herný pc|komplett pc|komplett-pc|kompletni pc|desktop pc|gaming pc|computer fisso|pc completo|ordenador de sobremesa|computador de secretária|computador desktop|computador fixo|ordinateur fixe|pc gamer|komputer stacjonarny|komputer gamingowy|gamingdator|speldator|stationär dator|stationær computer|pöytäkone|pelikone|konepaketti|lauaarvuti|mänguriarvuti|spēļu dators|stacionārais dators|stacionarūs kompiuteriai|žaidimų kompiuteriai|asztali számítógép|asztali gép|настолен компютър|геймърски компютър|σταθερός υπολογιστής|sistem pc|unitate pc|game pc",
    ("condition","used_claimed"): "rabljeno|korišteno|použité|používané|gebraucht|usato|usado|segunda mano|occasion|używany|gebruikt|begagnad|brugt|käytetty|kasutatud|lietots|naudotas|használt|втора употреба|използвано|μεταχειρισμένο|folosit|utilizat|second hand|б/у",
    ("condition","faulty"): "okvarjeno|nedelujoče|za dele|neispravno|za dijelove|nefunkční|nefunkčné|na díly|na diely|defekt|defective|faulty|guasto|non funzionante|per ricambi|da riparare|averiado|no funciona|para piezas|avariado|não funciona|para peças|défectueux|hors service|pour pièces|uszkodzony|na części|niet werkend|voor onderdelen|rikki|viallinen|vigane|varuosadeks|ar defektiem|neveikiantis|su defektu|hibás|alkatrésznek|за части|неработещ|повреден|неисправный|χαλασμένο|pentru piese|for parts|parts only",
    ("condition","untested"): "netestirano|netestované|ungetestet|non testato|sin probar|não testado|non testé|niet getest|otestad|utestet|testaamaton|teszteletlen|αδοκίμαστο|netestat|nepreizkušeno|untested",
    ("condition","refurbished"): "repasované|generalüberholt|refurbished|reconditionné",
    ("condition","new_sealed"): "nerozbalené|bontatlan|sealed|σφραγισμένο|sigilat",
    ("condition","new_open"): "rozbalené|resigilat",
    ("condition","new_claimed"): "novo|nové|neu|nuovo|neuf|nowy|nieuw|ny|uus|uusi|jauns|naujas|új|ново|καινούργιο|nou|new",
}
SEMANTICS={word.casefold():(group,kind) for (group,kind),words in _ALIASES.items()
           for word in words.split("|")}

@lru_cache(maxsize=128)
def _patterns(source):
    r=profile(source)
    if not r:
        return []
    groups={}
    for group,words in r["keyword_groups"].items():
        for word in words:
            groups.setdefault(word.casefold(),[word,set()])[1].add(group)
    return [(word,sorted(gs),re.compile(r"(?<!\w)"+re.escape(word).replace(r"\ ",r"[\s-]+")+r"(?!\w)",re.I),
             SEMANTICS.get(key)) for key,(word,gs) in sorted(groups.items())]

def keyword_hits(source, text):
    hits=[]
    for word,groups,pattern,semantic in _patterns(source):
        for m in pattern.finditer(text):
            h=dict(keyword=word,groups=groups,token=m.group(),offset=m.start())
            if semantic:
                h.update(hint_group=semantic[0],hint_type=semantic[1])
            hits.append(h)
    return sorted(hits,key=lambda h:(h["offset"],h["keyword"].casefold()))
