"""Offline-only import of public Facebook city evidence into the scope registry.

No HTTP requests, replay, tokens, cookies, or listing records. City page IDs
and captured route paths are separate evidence; neither qualifies live access.
"""
import argparse
import base64
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

COUNTRIES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia",
    "CY": "Cyprus", "CZ": "Czech Republic|Czechia", "DK": "Denmark",
    "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany",
    "GR": "Greece", "HU": "Hungary", "IE": "Ireland", "IT": "Italy",
    "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg", "MT": "Malta",
    "NL": "Netherlands|The Netherlands", "PL": "Poland", "PT": "Portugal",
    "RO": "Romania", "SK": "Slovakia", "SI": "Slovenia", "ES": "Spain",
    "SE": "Sweden",
}
ALIASES = {
    ("CZ", "Prague"): ("Praha",), ("PT", "Lisbon"): ("Lisboa",),
    ("PL", "Warsaw"): ("Warszawa",), ("RO", "Bucharest"): ("București",),
    ("AT", "Vienna"): ("Wien",), ("DE", "Munich"): ("München",),
    ("DE", "Cologne"): ("Köln",), ("DE", "Nuremberg"): ("Nürnberg",),
    ("DE", "Hanover"): ("Hannover",), ("IT", "Rome"): ("Roma",),
    ("IT", "Milan"): ("Milano",), ("IT", "Naples"): ("Napoli",),
    ("IT", "Florence"): ("Firenze",), ("IT", "Venice"): ("Venezia",),
    ("IT", "Genoa"): ("Genova",),
}
ROUTE = re.compile(r"^/marketplace/([a-zA-Z0-9_-]+)(?:/search)?/?$")


def normalized(s):
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", s.casefold())
                            if not unicodedata.combining(c)).split())


def city_keys(scope):
    country, city = scope["country"], scope["city"]
    return {normalized(x) for x in (city, *ALIASES.get((country, city), ()))}


def route_token(path):
    m = ROUTE.fullmatch(path)
    if m and m[1].lower() not in {"item", "search", "you", "create", "category"}:
        return m[1]
    return None


def read_har(path):
    raw = Path(path).read_bytes()
    capture = hashlib.sha256(raw).hexdigest()
    candidates, routes = set(), set()
    for entry in json.loads(raw.decode("utf-8-sig"))["log"]["entries"]:
        url = urlsplit(entry["request"]["url"])
        if url.scheme != "https" or url.hostname not in {"facebook.com", "www.facebook.com"}:
            continue
        response = entry["response"]
        content = response.get("content", {})
        if response.get("status") not in (0, 200) or not content.get("text"):
            continue
        body = content["text"]
        if content.get("encoding") == "base64":
            body = base64.b64decode(body).decode("utf-8")
        token = route_token(url.path)
        if token and entry["request"]["method"] == "GET":
            # A saved document route, not proof of an HTTP 200 or listing delivery.
            routes.add(token)
        try:
            obj = json.loads(body.removeprefix("for (;;);"))
        except (ValueError, TypeError):
            continue
        if not isinstance(obj, dict) or response.get("status") != 200:
            continue
        data = obj.get("data") or {}
        if url.path == "/api/graphql/" and isinstance(data, dict):
            result = data.get("city_street_search") or {}
            for edge in (result.get("street_results") or {}).get("edges", []):
                node = edge.get("node") or {}
                address = node.get("single_line_address") or ""
                pid = (node.get("page") or {}).get("id")
                if node.get("subtitle") == "City" and isinstance(pid, str) and pid.isascii() and pid.isdigit():
                    parts = [normalized(x) for x in address.split(",")]
                    if len(parts) == 2:
                        candidates.add((parts[0], parts[1], pid))
        elif url.path == "/ajax/bulk-route-definitions/":
            payloads = (obj.get("payload") or {}).get("payloads") or {}
            for route, value in payloads.items():
                token = route_token(urlsplit(route).path)
                if token and isinstance(value, dict) and value.get("result") and not value.get("error"):
                    routes.add(token)
    return capture, candidates, routes


def resolve(registry, captures):
    ids, route_evidence = defaultdict(lambda: defaultdict(set)), defaultdict(lambda: defaultdict(set))
    for capture, candidates, routes in captures:
        for scope in registry["scopes"]:
            key = scope["country"], scope["city"]
            names = city_keys(scope)
            countries = {normalized(x) for x in COUNTRIES[key[0]].split("|")}
            for city, country, pid in candidates:
                if city not in names or country not in countries:
                    continue
                ids[key][pid].add(capture)
                # A numeric route must equal the observed city ID. A named route
                # is only a same-capture matching candidate, not verified scope.
                for token in routes:
                    if token == pid or normalized(token.replace("-", " ").replace("_", " ")) in names:
                        route_evidence[key][token].add(capture)
    conflicts = []
    for scope in registry["scopes"]:
        key = scope["country"], scope["city"]
        matches = ids[key]
        old_id = scope.get("native_location_id")
        if old_id:
            matches.setdefault(old_id, set())
        if len(matches) > 1:
            conflicts.append(key)
            continue
        if matches:
            pid, evidence = next(iter(matches.items()))
            scope["native_location_id"] = pid
            scope["location_id_evidence_sha256"] = sorted(set(scope.get("location_id_evidence_sha256", [])) | evidence)
        if len(route_evidence[key]) == 1:
            token, evidence = next(iter(route_evidence[key].items()))
            route = "/marketplace/" + token + "/"
            if scope.get("captured_route_path") not in (None, route):
                conflicts.append(key)
                continue
            scope["captured_route_path"] = route
            scope["route_evidence_sha256"] = sorted(set(scope.get("route_evidence_sha256", [])) | evidence)
    return conflicts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("har", nargs="+", type=Path, help="HAR files or folders containing HARs")
    parser.add_argument("--registry", type=Path, default=Path(__file__).parent / "data/facebook_city_scopes.json")
    parser.add_argument("--output", type=Path, help="Write proposed registry; default is report only")
    args = parser.parse_args()
    files = sorted({f for p in args.har for f in (p.glob("*.har") if p.is_dir() else [p])})
    if not files:
        parser.error("No HAR files found")
    registry = json.loads(args.registry.read_text(encoding="utf-8-sig"))
    conflicts = resolve(registry, [read_har(p) for p in files])
    scopes = registry["scopes"]
    print(json.dumps({"locations": len(scopes), "ids": sum(bool(s.get("native_location_id")) for s in scopes),
                      "captured_routes": sum(bool(s.get("captured_route_path")) for s in scopes),
                      "conflicts": conflicts,
                      "unresolved": [s["country"] + ":" + s["city"] for s in scopes if not s.get("native_location_id")]},
                     ensure_ascii=True, indent=2))
    if args.output:
        if conflicts:
            parser.error("Conflicting evidence; no output written")
        if args.output.resolve() == args.registry.resolve():
            parser.error("Use a separate output path for review")
        args.output.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
