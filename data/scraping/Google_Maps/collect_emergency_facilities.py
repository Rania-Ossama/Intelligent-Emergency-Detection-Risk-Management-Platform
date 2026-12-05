"""
collect_emergency_facilities.py -- emergency-facility collector for Egypt
(Beni Suef, Minya, Assiut, Sohag, Qena, Luxor, Aswan, Cairo, Giza)
using the official Google Places API (New).

FACILITY TYPES
  hospital      Google type "hospital"      -> Nearby Search
  police        Google type "police"        -> Nearby Search
  fire_station  Google type "fire_station"  -> Nearby Search
  ambulance     Google has NO ambulance-station type, so ambulance stations are
                found with Text Search ("إسعاف", "ambulance") and kept only if the
                NAME says so. To avoid paying for empty desert, ambulance search runs
                only on map tiles where the other three types were already found.

HOW IT WORKS
1. COVERAGE BY GEOGRAPHY.  Every area's bounding box is cut into cells. Each cell is
   searched with the facility type as a hard filter. Google returns at most 20 results
   per call (60 for Text Search), so a full cell is split into 4 and searched again down
   to ~450 m. Dense Cairo/Giza start from smaller cells than the sparse Upper Egypt valley.
2. EVERYTHING RAW IS SAVED (ef_raw_places.jsonl + ef_cells_done.jsonl): an interrupted run
   resumes exactly where it stopped, and all filtering/cleaning can be re-run for free with
   --process-only.
3. NAME-BASED CLASSIFICATION.  Google's types are loose in Egypt (labs, pharmacies, vets,
   dental clinics and doctors' offices come back as "hospital"). Each record is classified
   from its name and either accepted, rejected with a reason (rejected_records.csv), or
   put in unclear_names.csv for a human decision. Nothing disappears silently.
4. CLEANING.  Governorate/district come from the place's OWN address (never from the search);
   Plus-codes, postal codes and "Unnamed Road" are stripped from addresses; phones are
   normalised to E.164; mixed Arabic+English names are split; duplicates and shared pins are
   detected per facility type.
5. OSM CROSS-CHECK.  Each pin is compared with OpenStreetMap features of the SAME type
   (hospital / police / fire station / ambulance station). A match within 150 m =
   cross_verified. OSM is downloaded in small cached tiles, so one failing tile no longer
   disables the whole check; --osm-file lets you supply an export manually.
6. REVIEW TOOLS.  review_map.html (colour = facility type, green ring = cross_verified) and
   needs_review.csv.

HONEST LIMIT: a Google pin is only as good as the listing behind it, and name-based
classification is a heuristic. The output tells you exactly which records still need a human.

USAGE
  python collect_emergency_facilities.py --dry-run
  python collect_emergency_facilities.py --governorate Cairo --category police     # cheap test
  python collect_emergency_facilities.py                                           # everything
  python collect_emergency_facilities.py --process-only                            # re-clean saved data
  python collect_emergency_facilities.py --process-only --osm-file osm_export.json # manual OSM data
"""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import time
import unicodedata
from bisect import bisect_left, bisect_right
from difflib import SequenceMatcher

import requests

API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip()

# =============================================================================
# CONFIG
# =============================================================================

# bounds = (south, west, north, east). "lookup": ask Google for the governorate's own
# viewport (falls back to "fallback"). Cairo/Giza are curated boxes of the built-up area
# (the huge desert parts of those governorates are left out on purpose; see the optional
# Bahariya entry at the bottom). "cell" = starting cell size in degrees (~111 km each).
AREAS = [
    {"name": "Beni Suef", "gov": "Beni Suef", "lookup": True,  "fallback": (28.60, 30.50, 29.50, 31.80), "cell": 0.25},
    {"name": "Minya",     "gov": "Minya",     "lookup": True,  "fallback": (27.40, 30.30, 28.90, 31.40), "cell": 0.25},
    {"name": "Assiut",    "gov": "Assiut",    "lookup": True,  "fallback": (26.60, 30.60, 27.75, 31.90), "cell": 0.25},
    {"name": "Sohag",     "gov": "Sohag",     "lookup": True,  "fallback": (26.05, 31.30, 27.00, 32.30), "cell": 0.25},
    {"name": "Qena",      "gov": "Qena",      "lookup": True,  "fallback": (25.60, 32.00, 26.50, 33.10), "cell": 0.25},
    {"name": "Luxor",     "gov": "Luxor",     "lookup": True,  "fallback": (25.10, 32.20, 25.90, 33.00), "cell": 0.25},
    {"name": "Aswan",     "gov": "Aswan",     "lookup": True,  "fallback": (22.00, 31.50, 25.10, 33.40), "cell": 0.25},
    {"name": "Cairo",     "gov": "Cairo",     "lookup": False, "fallback": (29.70, 31.10, 30.25, 32.00), "cell": 0.10},
    {"name": "Giza",      "gov": "Giza",      "lookup": False, "fallback": (29.30, 30.50, 30.30, 31.40), "cell": 0.10},
    # Optional: Bahariya Oasis (Giza governorate, far western desert). Set enabled True to include.
    {"name": "Giza-Bahariya", "gov": "Giza",  "lookup": False, "fallback": (28.20, 28.70, 28.60, 29.20), "cell": 0.25, "enabled": False},
]
BOUNDS_OVERRIDE = {}   # e.g. {"Cairo": (29.7, 31.1, 30.25, 32.0)}

GOV_ALIASES = {
    "Beni Suef": ["beni suef", "bani suwayf", "beni suweif", "bani sweif", "بني سويف"],
    "Minya": ["minya", "minia", "el minya", "al minya", "المنيا"],
    "Assiut": ["assiut", "asyut", "asiut", "اسيوط"],
    "Sohag": ["sohag", "suhag", "sohaj", "سوهاج"],
    "Qena": ["qena", "qina", "قنا"],
    "Luxor": ["luxor", "al uqsur", "el uqsur", "الاقصر"],
    "Aswan": ["aswan", "assuan", "uswan", "اسوان"],
    "Cairo": ["cairo", "al qahirah", "el qahira", "al qahira", "القاهره"],
    "Giza": ["giza", "al jizah", "el giza", "al gizah", "gizeh", "الجيزه"],
}

# Facility types. mode "nearby" = Nearby Search by Google type; "text" = Text Search by name.
CATEGORIES = {
    "hospital":     {"mode": "nearby", "types": ["hospital"],     "prefix": "H", "color": "#d32f2f", "label": "Hospital"},
    "police":       {"mode": "nearby", "types": ["police"],       "prefix": "P", "color": "#1565c0", "label": "Police"},
    "fire_station": {"mode": "nearby", "types": ["fire_station"], "prefix": "F", "color": "#ef6c00", "label": "Fire station"},
    "ambulance":    {"mode": "text",   "queries": ["إسعاف", "ambulance"], "prefix": "A", "color": "#2e7d32", "label": "Ambulance"},
}
AMBULANCE_TILE_DEG = 0.1      # ambulance search tiles = areas of this size where other facilities exist

LANGUAGE_CODE = "ar"
MIN_CELL_DEG = 0.004          # smallest cell we split down to (~450 m)
MAX_RESULTS = 20              # Nearby Search hard cap per call
TEXT_MAX_PAGES = 3            # Text Search returns at most 3 pages of 20
CALL_DELAY_SEC = 0.25
MAX_RETRIES = 5
CIRCUIT_BREAKER_THRESHOLD = 3

# Verification / cleaning thresholds
OSM_CONFIRM_M = 150
OSM_SEARCH_RADIUS_M = 2000
OSM_TILE_DEG = 0.5
OSM_TILE_MARGIN_DEG = 0.03
OSM_DELAY_SEC = 1.5
DUP_RADIUS_M = 120
SHARED_PIN_M = 25
CROSS_LANG_DUP_M = 40
COLOCATED_M = 60

# Budget guard (ESTIMATES - check Cloud Console -> Billing -> Reports; requesting phone
# numbers puts these calls in the Enterprise tier). BUDGET_USD_LIMIT includes spend already
# recorded in spend_tracker.json from earlier runs.
NEARBY_SEARCH_COST_PER_CALL = 0.035
TEXT_SEARCH_COST_PER_CALL = 0.035
BUDGET_USD_LIMIT = 250.0

# Files (ef_ prefix keeps these separate from earlier scrapes)
RAW_PATH = "ef_raw_places.jsonl"
CELLS_PATH = "ef_cells_done.jsonl"
BOUNDS_PATH = "ef_bounds.json"
OSM_DIR = "ef_osm_tiles"
SPEND_TRACKER_PATH = "spend_tracker.json"
OUTPUT_PATH = "emergency_facilities.csv"
REVIEW_PATH = "needs_review.csv"
UNCLEAR_PATH = "unclear_names.csv"
REJECTED_PATH = "rejected_records.csv"
MAP_PATH = "review_map.html"

NEARBY_URL = "https://places.googleapis.com/v1/places:searchNearby"
TEXT_URL = "https://places.googleapis.com/v1/places:searchText"
OVERPASS_URLS = ["https://overpass-api.de/api/interpreter",
                 "https://overpass.kumi.systems/api/interpreter"]

PLACE_FIELDS = [
    "places.id", "places.displayName", "places.formattedAddress", "places.addressComponents",
    "places.location", "places.viewport", "places.businessStatus", "places.primaryType",
    "places.types", "places.nationalPhoneNumber", "places.internationalPhoneNumber",
    "places.googleMapsUri",
]
NEARBY_MASK = ",".join(PLACE_FIELDS)
TEXT_MASK = ",".join(PLACE_FIELDS + ["nextPageToken"])

CSV_COLUMNS = [
    "facility_id", "facility_type", "facility_subtype", "facility_name", "normalized_name",
    "alternate_names", "original_name", "name_language", "name_is_generic",
    "governorate", "district", "district_clean", "district_type",
    "latitude", "longitude", "coordinate_status", "coordinate_source", "coord_uncertainty_km",
    "entity_type", "facility_category", "specialty_tags", "maternal_relevance", "operator_type",
    "existence_status", "confidence_level", "confidence_rank", "has_official_source",
    "n_distinct_sources", "primary_source", "sources",
    "address_clean", "address_raw", "plus_code", "address_inferred",
    "phone_primary", "phone_e164", "phone_all", "phone_type", "has_phone",
    "business_status", "review_flag", "quality_flags",
    "place_id", "google_maps_uri", "osm_nearest_m", "osm_nearest_name", "osm_ref",
    "location_verification", "verification_notes",
]


# =============================================================================
# Errors, spend tracking, HTTP with backoff
# =============================================================================

class QuotaExhausted(Exception):
    pass


class BudgetExceeded(Exception):
    pass


SPEND = {"text_search_calls": 0, "place_details_calls": 0, "nearby_search_calls": 0, "estimated_usd": 0.0}


def load_spend():
    if os.path.exists(SPEND_TRACKER_PATH):
        try:
            with open(SPEND_TRACKER_PATH, "r", encoding="utf-8") as f:
                SPEND.update(json.load(f))
        except json.JSONDecodeError:
            pass
    if SPEND["estimated_usd"] > 0:
        print(f"[spend] resuming with ${SPEND['estimated_usd']:.2f} already spent in prior runs")


def record_spend(kind, cost):
    key = f"{kind}_calls"
    SPEND[key] = SPEND.get(key, 0) + 1
    SPEND["estimated_usd"] = SPEND.get("estimated_usd", 0.0) + cost
    with open(SPEND_TRACKER_PATH, "w", encoding="utf-8") as f:
        json.dump(SPEND, f, indent=2)
    if SPEND["estimated_usd"] >= BUDGET_USD_LIMIT:
        raise BudgetExceeded(
            f"Estimated spend (${SPEND['estimated_usd']:.2f}) reached BUDGET_USD_LIMIT "
            f"(${BUDGET_USD_LIMIT:.2f}). Everything collected so far is saved. Check Cloud Console -> "
            f"Billing -> Reports, then raise BUDGET_USD_LIMIT to continue.")


def request_with_backoff(method, url, **kwargs):
    delay = 2.0
    resp = None
    for attempt in range(1, MAX_RETRIES + 1):
        resp = requests.request(method, url, timeout=60, **kwargs)
        if resp.status_code == 429 or resp.status_code >= 500:
            try:
                msg = resp.json().get("error", {}).get("message", "")
            except Exception:
                msg = resp.text[:300]
            if resp.status_code == 429 and "per day" in msg.lower():
                raise QuotaExhausted(
                    f"Daily quota exhausted: {msg}\nDaily quotas reset around midnight Pacific Time. "
                    f"Everything collected so far is saved; re-run later.")
            wait = float(resp.headers.get("Retry-After") or delay)
            print(f"  .. {resp.status_code} (attempt {attempt}/{MAX_RETRIES}), waiting {wait:.0f}s. {msg[:150]}")
            time.sleep(wait)
            delay *= 2
            continue
        return resp
    return resp


# =============================================================================
# Text helpers
# =============================================================================

_AR_MARKS = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0640]")


def norm_text(s):
    """Aggressive normalisation for MATCHING only."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", s).lower()
    s = _AR_MARKS.sub("", s)
    s = re.sub("[إأآٱ]", "ا", s)
    s = s.replace("ى", "ي").replace("ة", "ه").replace("ئ", "ي").replace("ؤ", "و")
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def stem_tokens(norm):
    out = []
    for t in norm.split():
        if t.startswith("لل") and len(t) > 4:
            t = t[2:]
        elif t.startswith("ال") and len(t) > 3:
            t = t[2:]
        out.append(t)
    return " ".join(out)


def snorm(s):
    """norm_text + Arabic definite-article stripping: 'المركز الصحي' -> 'مركز صحي'."""
    return stem_tokens(norm_text(s))


def normalize_arabic(text):
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[\u064B-\u0652]", "", text)
    text = re.sub(r"[إأآا]", "ا", text)
    return text.replace("ى", "ي").strip()


def is_arabic(text):
    return bool(re.search(r"[\u0600-\u06FF]", text or ""))


def kw(*words):
    return tuple(snorm(w) for w in words)


def has_sub(sn, subs):
    return any(s and s in sn for s in subs)


def first_pos(sn, subs=(), toks=()):
    pos = [sn.find(s) for s in subs if s and s in sn]
    for t in toks:
        m = re.search(rf"(?<!\S){re.escape(t)}(?!\S)", sn)
        if m:
            pos.append(m.start())
    return min(pos) if pos else None


GOV_INDEX = {g: [snorm(a) for a in al] for g, al in GOV_ALIASES.items()}


def match_alias(sn):
    for gov, aliases in GOV_INDEX.items():
        for a in aliases:
            if re.search(rf"(^|\s){re.escape(a)}(\s|$)", sn):
                return gov
    return None


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# =============================================================================
# PHASE 1 - collection
# =============================================================================

def lookup_governorate_bounds(gov):
    headers = {"Content-Type": "application/json", "X-Goog-Api-Key": API_KEY,
               "X-Goog-FieldMask": "places.id,places.displayName,places.types,places.viewport"}
    body = {"textQuery": f"{gov} Governorate, Egypt", "regionCode": "EG", "languageCode": "en", "pageSize": 5}
    resp = request_with_backoff("POST", TEXT_URL, headers=headers, json=body)
    if resp.status_code != 200:
        print(f"  !! bounds lookup for {gov} failed: {resp.status_code} {resp.text[:200]}")
        return None
    record_spend("text_search", TEXT_SEARCH_COST_PER_CALL)
    for p in resp.json().get("places", []):
        if "administrative_area_level_1" in p.get("types", []) and p.get("viewport"):
            lo, hi = p["viewport"]["low"], p["viewport"]["high"]
            b = (lo["latitude"], lo["longitude"], hi["latitude"], hi["longitude"])
            if 21.5 <= b[0] < b[2] <= 31.8 and 24 <= b[1] < b[3] <= 37 and (b[2] - b[0]) <= 6 and (b[3] - b[1]) <= 6:
                return b
    return None


def get_bounds(area, allow_api=True):
    name = area["name"]
    if name in BOUNDS_OVERRIDE:
        return tuple(BOUNDS_OVERRIDE[name]), "override"
    if not area.get("lookup"):
        return tuple(area["fallback"]), "curated_approximate"
    cache = {}
    if os.path.exists(BOUNDS_PATH):
        with open(BOUNDS_PATH, "r", encoding="utf-8") as f:
            cache = json.load(f)
    if name in cache:
        return tuple(cache[name]["bounds"]), cache[name]["source"]
    b = lookup_governorate_bounds(area["gov"]) if allow_api else None
    source = "google_viewport"
    if b is None:
        b, source = tuple(area["fallback"]), "fallback_approximate"
    if allow_api:
        cache[name] = {"bounds": list(b), "source": source}
        with open(BOUNDS_PATH, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2)
    return tuple(b), source


def grid_cells(bounds, step):
    s, w, n, e = bounds
    cells, lat = [], s
    while lat < n:
        lon = w
        while lon < e:
            cells.append((round(lat, 6), round(lon, 6), round(lat + step, 6), round(lon + step, 6)))
            lon += step
        lat += step
    return cells


def split4(cell):
    s, w, n, e = cell
    ml, mo = (s + n) / 2, (w + e) / 2
    return [(s, w, ml, mo), (s, mo, ml, e), (ml, w, n, mo), (ml, mo, n, e)]


def cell_key(cell):
    return ",".join(f"{v:.5f}" for v in cell)


def cell_circle(cell):
    s, w, n, e = cell
    clat, clon = (s + n) / 2, (w + e) / 2
    return clat, clon, min(max(haversine_m(clat, clon, n, e) * 1.02, 50.0), 50000.0)


def is_ambulance_place(p):
    sn = snorm(((p.get("displayName") or {}).get("text")) or "")
    return "اسعاف" in sn or "ambulance" in sn


def search_nearby_cell(cell, cfg):
    clat, clon, radius = cell_circle(cell)
    headers = {"Content-Type": "application/json", "X-Goog-Api-Key": API_KEY, "X-Goog-FieldMask": NEARBY_MASK}
    body = {"includedTypes": cfg["types"], "maxResultCount": MAX_RESULTS, "languageCode": LANGUAGE_CODE,
            "regionCode": "EG",
            "locationRestriction": {"circle": {"center": {"latitude": clat, "longitude": clon}, "radius": radius}}}
    resp = request_with_backoff("POST", NEARBY_URL, headers=headers, json=body)
    if resp.status_code != 200:
        raise requests.HTTPError(f"{resp.status_code}: {resp.text[:300]}", response=resp)
    places = resp.json().get("places", [])
    return places, len(places) >= MAX_RESULTS, 1


def search_text_cell(cell, query):
    s, w, n, e = cell
    headers = {"Content-Type": "application/json", "X-Goog-Api-Key": API_KEY, "X-Goog-FieldMask": TEXT_MASK}
    relevant, calls, token, last_rel = [], 0, None, 0
    for page in range(1, TEXT_MAX_PAGES + 1):
        body = {"textQuery": query, "pageSize": 20, "languageCode": LANGUAGE_CODE, "regionCode": "EG",
                "locationRestriction": {"rectangle": {"low": {"latitude": s, "longitude": w},
                                                       "high": {"latitude": n, "longitude": e}}}}
        if token:
            body["pageToken"] = token
        resp = request_with_backoff("POST", TEXT_URL, headers=headers, json=body)
        if resp.status_code != 200:
            raise requests.HTTPError(f"{resp.status_code}: {resp.text[:300]}", response=resp)
        calls += 1
        data = resp.json()
        rel = [p for p in data.get("places", []) if is_ambulance_place(p)]
        relevant.extend(rel)
        last_rel = len(rel)
        token = data.get("nextPageToken")
        if not token or last_rel == 0:        # results are relevance-ranked: stop when a page has no match
            break
        time.sleep(0.5)
    saturated = bool(token) and last_rel >= 1
    return relevant, saturated, calls


def load_cell_state():
    state = {}
    if os.path.exists(CELLS_PATH):
        with open(CELLS_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        d = json.loads(line)
                        state[d["key"]] = {"n": d["n"], "saturated": d["saturated"]}
                    except (json.JSONDecodeError, KeyError):
                        pass
    return state


def explore(ctx, cat, gov, cells, search_fn, prefix, kind):
    """Adaptive search: split a cell into 4 whenever it comes back full."""
    stack = list(cells)
    cost = NEARBY_SEARCH_COST_PER_CALL if kind == "nearby_search" else TEXT_SEARCH_COST_PER_CALL
    while stack:
        cell = stack.pop()
        skey = f"{prefix}|{cell_key(cell)}"
        st = ctx["state"].get(skey)
        if st is None:
            if ctx["fail"] >= CIRCUIT_BREAKER_THRESHOLD:
                raise QuotaExhausted(
                    f"{ctx['fail']} consecutive API failures - stopping instead of hammering the API. "
                    f"Progress is saved; check the error above, then re-run.")
            try:
                places, saturated, ncalls = search_fn(cell)
            except requests.HTTPError as e:
                print(f"  !! cell {skey} failed: {e}")
                ctx["fail"] += 1
                continue
            ctx["fail"] = 0
            for p in places:
                p["_gov"], p["_cat"], p["_cell"] = gov, cat, skey
                ctx["raw"].write(json.dumps(p, ensure_ascii=False) + "\n")
            ctx["raw"].flush()
            st = {"n": len(places), "saturated": saturated}
            ctx["state"][skey] = st
            ctx["cells"].write(json.dumps({"key": skey, **st}) + "\n")
            ctx["cells"].flush()
            ctx["calls"] += ncalls
            if ctx["calls"] % 25 < ncalls:
                print(f"  ... {ctx['calls']} API calls this run, ${SPEND['estimated_usd']:.2f} est. spend")
            for _ in range(ncalls):
                record_spend(kind, cost)          # may raise BudgetExceeded (data already saved)
            time.sleep(CALL_DELAY_SEC)
        if st["saturated"]:
            if (cell[2] - cell[0]) > MIN_CELL_DEG * 1.01:
                stack.extend(split4(cell))
            else:
                ctx["sat_min"].append(skey)


def populated_tiles(nearby_cats):
    """Tiles (with their governorate) where at least one non-ambulance facility was found."""
    tiles = {}
    if not os.path.exists(RAW_PATH):
        return tiles
    step = AMBULANCE_TILE_DEG
    with open(RAW_PATH, "r", encoding="utf-8") as f:
        for line in f:
            try:
                p = json.loads(line)
            except json.JSONDecodeError:
                continue
            if p.get("_cat") not in nearby_cats:
                continue
            loc = p.get("location") or {}
            if loc.get("latitude") is None:
                continue
            i, j = math.floor(loc["latitude"] / step), math.floor(loc["longitude"] / step)
            tiles.setdefault((i, j), p.get("_gov"))
    return tiles


def collect(areas, categories, dry_run=False):
    plan, total_roots = {}, 0
    nearby_cats = [c for c in categories if CATEGORIES[c]["mode"] == "nearby"]
    for area in areas:
        bounds, source = get_bounds(area, allow_api=not dry_run)
        roots = grid_cells(bounds, area["cell"])
        plan[area["name"]] = (area, bounds, roots)
        total_roots += len(roots)
        print(f"[bounds] {area['name']}: {tuple(round(x, 3) for x in bounds)} ({source}), "
              f"{len(roots)} root cells of {area['cell']} deg")
    min_calls = total_roots * len(nearby_cats)
    print(f"\n[estimate] at least {min_calls} Nearby Search calls (~${min_calls * NEARBY_SEARCH_COST_PER_CALL:.2f}) "
          f"for {', '.join(nearby_cats) or 'no nearby categories'}. Dense Cairo/Giza/city cells split further, "
          f"so expect roughly 2-4x that.")
    if "ambulance" in categories:
        q = len(CATEGORIES["ambulance"]["queries"])
        print(f"[estimate] ambulance: Text Search on populated {AMBULANCE_TILE_DEG} deg tiles only "
              f"(typically a few hundred tiles x {q} queries); exact count known after the other types are collected.")
    print(f"[estimate] budget guard stops at ${BUDGET_USD_LIMIT:.0f} total (already used: ${SPEND['estimated_usd']:.2f}).")
    if dry_run:
        print("[dry-run] no API calls made.")
        return

    ctx = {"state": load_cell_state(), "fail": 0, "calls": 0, "sat_min": [],
           "raw": open(RAW_PATH, "a", encoding="utf-8"), "cells": open(CELLS_PATH, "a", encoding="utf-8")}
    try:
        for cat in nearby_cats:
            cfg = CATEGORIES[cat]
            for name, (area, bounds, roots) in plan.items():
                print(f"\n=== {cat} / {name} ===")
                explore(ctx, cat, area["gov"], roots, lambda c, cfg=cfg: search_nearby_cell(c, cfg),
                        cat, "nearby_search")
        if "ambulance" in categories:
            tiles = populated_tiles(set(CATEGORIES) - {"ambulance"})
            step = AMBULANCE_TILE_DEG
            area_gov = {a["gov"] for a, _, _ in plan.values()}
            tile_cells = [(round(i * step, 6), round(j * step, 6), round((i + 1) * step, 6), round((j + 1) * step, 6), g)
                          for (i, j), g in tiles.items() if g in area_gov]
            if not tile_cells:
                print("\n[ambulance] no other facilities found yet in these areas; falling back to root cells "
                      "(more expensive). Run hospital/police/fire first for the cheap path.")
                for name, (area, bounds, roots) in plan.items():
                    tile_cells += [(*c, area["gov"]) for c in roots]
            print(f"\n=== ambulance: {len(tile_cells)} tiles x {len(CATEGORIES['ambulance']['queries'])} queries ===")
            for qi, query in enumerate(CATEGORIES["ambulance"]["queries"]):
                by_gov = {}
                for *c, g in tile_cells:
                    by_gov.setdefault(g, []).append(tuple(c))
                for g, cells in by_gov.items():
                    explore(ctx, "ambulance", g, cells, lambda c, q=query: search_text_cell(c, q),
                            f"ambulance#{qi}", "text_search")
    finally:
        ctx["raw"].close()
        ctx["cells"].close()
    if ctx["sat_min"]:
        print(f"\n[warning] {len(ctx['sat_min'])} tiny cells were still full - some facilities there may be missing: "
              f"{ctx['sat_min'][:5]}")
    print(f"\n[collect] done: {ctx['calls']} API calls this run.")


# =============================================================================
# PHASE 2a - classification (name-based; Google's types are loose in Egypt)
# =============================================================================

HOSP_SUB = kw("مستشفى", "hospital")
VET = (kw("بيطر", "veterinar"), {"vet", "vets"})
PHARM = (kw("صيدل", "pharmac", "drugstore"), {"pharma"})
LAB = (kw("معمل", "معامل", "مختبر", "تحاليل", "laborator"), {"lab", "labs"})
RADIO = (kw("اشعه", "سونار", "رنين", "radiolog", "x ray", "xray"), {"scan", "mri", "ct", "sonar"})
DENTAL = (kw("اسنان", "dental", "dentist", "orthodont"), set())
PHYSIO = (kw("علاج طبيعي", "تاهيل", "physio"), set())
SUPPLIES = (kw("مستلزمات", "اجهزه طبيه", "معدات طبيه", "medical suppl", "medical equip"), {"supplies", "equipment"})
ASSOC = (kw("جمعيه", "موسسه", "مؤسسه", "foundation", "association", "charity"), {"ngo"})
HEALTH_ADMIN = (kw("اداره صحيه", "اداره صحه", "مديريه الصحه", "مديريه الشئون", "مديريه الشؤون", "اداره طبيه"), set())
DISPENSARY = (kw("مستوصف"), set())
CLINIC = (kw("عياد", "clinic"), set())
DOCTOR = ((), {"د", "دكتور", "دكتوره", "dr", "doctor", "prof", "professor", "استاذ"})
PRIMARY_SUB = kw("وحده صحيه", "وحده طب اسره", "مركز صحي", "مركز طب اسره", "طب اسره", "رعايه اوليه",
                 "primary health", "family medicine")

EXCL_ORDER = [("veterinary", VET), ("pharmacy", PHARM), ("laboratory", LAB), ("radiology_center", RADIO),
              ("dental", DENTAL), ("physiotherapy", PHYSIO), ("medical_supplies", SUPPLIES),
              ("association_or_ngo", ASSOC), ("health_administration", HEALTH_ADMIN),
              ("dispensary", DISPENSARY), ("clinic", CLINIC), ("doctor_office", DOCTOR)]
POSITION_RULE = {"pharmacy", "laboratory", "radiology_center", "clinic", "dental", "physiotherapy",
                 "medical_supplies", "dispensary", "health_administration"}


def excl_class(sn, tk):
    """First non-hospital class whose keywords appear in the name, else None."""
    for cls, (subs, toks) in EXCL_ORDER:
        if has_sub(sn, subs) or (tk & toks):
            return cls
    if has_sub(sn, PRIMARY_SUB) or ("وحده" in tk and "صحيه" in tk) or "phc" in tk:
        return "primary_care_unit"
    return None


def excl_pos(sn, tk, cls):
    for c, (subs, toks) in EXCL_ORDER:
        if c == cls:
            return first_pos(sn, subs, toks)
    if cls == "primary_care_unit":
        return first_pos(sn, PRIMARY_SUB, ())
    return None


MEDCENTER_SUB = kw("مركز طبي", "مجمع طبي", "مركز تخصصي", "medical center", "medical centre", "medical complex",
                   "specialized center", "specialist center", "specialty center", "speciality center",
                   "surgical center", "مركز جراحه", "heart center", "cardiac center", "cancer center", "معهد", "institute")

AMB_SUB = kw("اسعاف", "ambulance")
AMB_TRAINING = kw("اسعافات", "first aid", "تدريب", "دورات", "training", "courses")
AMB_SUPPLIES = kw("مستلزمات", "supplies", "equipment", "معدات")
AMB_PRIVATE = kw("خاص", "private", "شركه", "company", "خدمات", "service", "rent", "ايجار", "تاجير", "سيارات اسعاف")
AMB_PUBLIC = kw("هيئه الاسعاف", "نقطه اسعاف", "محطه اسعاف", "مركز اسعاف", "وزاره الصحه", "egyptian ambulance")

POLICE_REJECT = [
    ("civil_registry", kw("احوال مدنيه", "سجل مدني", "civil status", "civil registry")),
    ("passports", kw("جوازات", "passport")),
    ("licensing", kw("تراخيص", "ترخيص", "licens")),
    ("prison", kw("سجن", "prison", "correctional")),
    ("prosecution", kw("نيابه", "prosecution")),
    ("court", kw("محكمه", "court")),
    ("club", kw("نادي", "club")),
    ("police_academy", kw("اكاديميه", "كليه الشرطه", "academy")),
    ("private_company", kw("شركه", "حراسه", "company")),
]
FIRE_REJECT = kw("شركه", "مصنع", "تجاره", "مستلزمات", "طفايات", "مقاولات", "للسلامه", "systems", "equipment",
                 "safety", "supplies", "trading", "company", "contracting", "extinguisher")
FIRE_SUB = kw("مطافي", "اطفاء", "اطفاي", "حمايه مدنيه", "دفاع مدني", "fire station", "fire department", "fire brigade",
              "fire fighting", "firefighting", "civil defense", "civil defence", "civil protection", "fire dept")


def R(decision, cat, subtype="", reason="", flags=None, operator=""):
    return {"decision": decision, "cat": cat, "subtype": subtype, "reason": reason,
            "flags": list(flags or []), "operator": operator}


def classify_ambulance(sn, tk, hosp):
    if has_sub(sn, AMB_TRAINING):
        return R("reject", "ambulance", reason="excluded:first_aid_training")
    if has_sub(sn, AMB_SUPPLIES):
        return R("reject", "ambulance", reason="excluded:medical_supplies")
    if not has_sub(sn, AMB_SUB):
        return R("unclear", "ambulance", reason="name_has_no_ambulance_word")
    if hosp:
        return R("accept", "ambulance", "hospital_ambulance_point", operator="unknown")
    if has_sub(sn, AMB_PRIVATE) and not has_sub(sn, AMB_PUBLIC):
        return R("accept", "ambulance", "private_ambulance_service", operator="private")
    return R("accept", "ambulance", "ambulance_station", operator="public" if has_sub(sn, AMB_PUBLIC) else "unknown")


def classify_police(sn, tk):
    for cls, subs in POLICE_REJECT:
        if has_sub(sn, subs):
            return R("reject", "police", reason=f"excluded:{cls}")
    if has_sub(sn, kw("شرطه سياحه", "tourist police")):
        return R("accept", "police", "tourist_police", operator="public")
    if has_sub(sn, kw("مرور", "traffic")):
        return R("accept", "police", "traffic_police", operator="public")
    if has_sub(sn, kw("مباحث")):
        return R("accept", "police", "investigation_unit", operator="public")
    if has_sub(sn, kw("مديريه امن", "security directorate")):
        return R("accept", "police", "security_directorate", operator="public")
    if has_sub(sn, kw("شرطه", "police")):
        station = has_sub(sn, kw("قسم", "مركز", "نقطه", "station", "point", "dept", "department", "كمين"))
        return R("accept", "police", "police_station" if station else "police_other", operator="public")
    if re.match(r"^(قسم|مركز|نقطه)(\s|$)", sn):
        return R("accept", "police", "police_station", flags=["name_lacks_police_word"], operator="public")
    return R("unclear", "police", reason="name_has_no_police_keyword")


def classify_fire(sn, tk):
    if has_sub(sn, FIRE_REJECT):
        return R("reject", "fire_station", reason="excluded:fire_safety_company")
    if has_sub(sn, FIRE_SUB):
        sub = "civil_defense" if has_sub(sn, kw("حمايه مدنيه", "دفاع مدني", "civil")) else "fire_station"
        return R("accept", "fire_station", sub, operator="public")
    return R("unclear", "fire_station", reason="name_has_no_fire_keyword")


def classify_one(cat, sn, tk):
    hosp = has_sub(sn, HOSP_SUB)
    if cat == "ambulance":
        return classify_ambulance(sn, tk, hosp)
    amb = has_sub(sn, AMB_SUB)
    if has_sub(sn, VET[0]) or (tk & VET[1]):                        # "المستشفى البيطري" is not a hospital
        return R("reject", cat, reason="excluded:veterinary")
    if hosp:
        hpos = first_pos(sn, HOSP_SUB, ())
        ex = excl_class(sn, tk)
        flags = []
        if ex:
            p = excl_pos(sn, tk, ex)
            if ex in POSITION_RULE and p is not None and hpos is not None and p < hpos:
                return R("reject", "hospital", reason=f"excluded:{ex}")      # e.g. "صيدلية المستشفى"
            flags.append(f"name_mentions_{ex}")
        return R("accept", "hospital", "hospital", flags=flags)
    if cat == "hospital":
        if amb:
            r = classify_ambulance(sn, tk, False)
            if r["decision"] != "unclear":
                return r
        ex = excl_class(sn, tk)
        if ex:
            return R("reject", "hospital", reason=f"excluded:{ex}")
        if has_sub(sn, MEDCENTER_SUB):
            return R("accept", "hospital", "medical_center", flags=["name_lacks_hospital_word"])
        return R("unclear", "hospital", reason="name_has_no_facility_keyword")
    if cat == "police":
        return classify_police(sn, tk)
    if cat == "fire_station":
        return classify_fire(sn, tk)
    return R("unclear", cat, reason="unknown_category")


def classify(p, sn, tk):
    results = [classify_one(c, sn, tk) for c in (p.get("_cats") or [p.get("_cat")])]
    for r in results:
        if r["decision"] == "accept":
            return r
    for r in results:
        if r["decision"] == "unclear":
            return r
    return results[0]


# --- hospital attributes ---------------------------------------------------
SPECIALTIES = {
    "maternity": (kw("نساء", "ولاده", "توليد", "امومه", "maternity", "obstetric", "gynec", "gynaec", "women", "womens"), set()),
    "pediatric": (kw("اطفال", "children", "pediatric", "paediatric"), {"nicu"}),
    "cardiac": (kw("قلب", "cardiac", "cardio", "heart"), set()),
    "oncology": (kw("اورام", "سرطان", "cancer", "oncolog"), set()),
    "ophthalmology": (kw("رمد", "عيون", "ophthalm"), {"eye"}),
    "psychiatric": (kw("نفسيه", "psychiat", "mental"), set()),
    "orthopedic": (kw("عظام", "orthop"), set()),
    "chest": (kw("صدر", "chest"), set()),
    "kidney": (kw("غسيل كلوي", "كلويه", "kidney", "renal"), {"كلي", "كلوي"}),
    "burns": (kw("حروق", "burn"), set()),
    "infectious": (kw("حميات", "fever", "infectious"), set()),
    "ent": (kw("انف واذن"), {"ent"}),
    "dermatology": (kw("جلديه", "dermat", "skin"), set()),
    "neurology": (kw("اعصاب", "neuro"), set()),
    "liver": (kw("كبد", "liver", "hepat"), set()),
    "rehabilitation": (kw("تاهيل", "rehab"), set()),
    "surgical": (kw("جراحه", "surgery", "surgical", "جراحات"), set()),
    "emergency": (kw("طوارئ", "emergency"), set()),
}
NON_MATERNAL = {"cardiac", "oncology", "ophthalmology", "psychiatric", "orthopedic", "chest", "kidney", "burns",
                "infectious", "ent", "dermatology", "neurology", "liver", "rehabilitation", "pediatric"}
RESTRICTED_SUB = kw("عسكري", "القوات المسلحه", "جيش", "military", "armed forces", "شرطه", "police", "سجون")
PUBLIC_SUB = kw("تامين صحي", "health insurance", "وزاره الصحه", "حكومي")


def specialty_tags(sn, tk):
    return [t for t, (subs, toks) in SPECIALTIES.items() if has_sub(sn, subs) or (tk & toks)]


def hospital_attrs(sn, tk, subtype):
    tags = specialty_tags(sn, tk)
    if has_sub(sn, kw("جامع", "university")):
        et = "university_hospital"
    elif has_sub(sn, kw("مركزي", "central")):
        et = "central_hospital"
    elif "chest" in tags:
        et = "chest_hospital"
    elif "maternity" in tags:
        et = "women_hospital"
    elif "عام" in tk or "general" in tk:
        et = "general_hospital"
    else:
        et = "hospital_unspecified"
    if has_sub(sn, RESTRICTED_SUB):
        cat = "restricted_access_hospital"
    elif "maternity" in tags:
        cat = "maternity_hospital"
    elif set(tags) & NON_MATERNAL and et in ("hospital_unspecified", "chest_hospital"):
        cat = "specialty_hospital_non_maternal"
    elif et in ("central_hospital", "general_hospital", "university_hospital") or has_sub(sn, PUBLIC_SUB):
        cat = "public_general_hospital"
    else:
        cat = "private_or_unclassified_hospital"
    if subtype == "medical_center":
        cat = "clinic_or_center" if cat == "private_or_unclassified_hospital" else cat
    if "maternity" in tags:
        rel = "likely"
    elif set(tags) & NON_MATERNAL and et not in ("central_hospital", "general_hospital", "university_hospital"):
        rel = "unlikely"
    else:
        rel = "possible"
    operator = "public" if cat in ("public_general_hospital", "restricted_access_hospital") else "unknown"
    return et, cat, tags, rel, operator


# =============================================================================
# PHASE 2b - cleaning helpers
# =============================================================================

_PLUS = re.compile(r"^\s*([A-Z0-9]{4,8}\+[A-Z0-9]{2,3})\s*[،,]?\s*")


def clean_address(raw):
    """Returns (clean_address, plus_code, flags)."""
    if not raw:
        return "", "", []
    s, flags, plus = raw.strip(), [], ""
    m = _PLUS.match(s)
    if m:
        plus = m.group(1)
        s = s[m.end():]
        flags.append("plus_code_address")
    if re.search(r"unnamed road", s, re.I):
        s = re.sub(r"unnamed road\s*[،,]?\s*", "", s, flags=re.I)
        flags.append("address_unnamed_road")
    s = re.sub(r"[،,]\s*(مصر|egypt)\s*$", "", s, flags=re.I)     # trailing country
    s = re.sub(r"\s+\d{4,7}\s*$", "", s)                         # trailing postal code
    s = re.sub(r"([،,]\s*){2,}", "، ", s).strip(" ،,")
    return s, plus, flags


def clean_phones(p):
    """Normalise Egyptian numbers. Returns dict(primary, e164, all, type, flags)."""
    out = {"primary": "", "e164": "", "all": "", "type": "", "flags": []}
    cands = []
    for raw in (p.get("internationalPhoneNumber"), p.get("nationalPhoneNumber")):
        if not raw:
            continue
        d = re.sub(r"\D", "", raw)
        if raw.strip().startswith("+20"):
            nsn = d[2:]
        elif d.startswith("0"):
            nsn = d[1:]
        else:
            nsn = d
        cands.append((raw, nsn, d))
    seen, valid = set(), []
    for raw, nsn, d in cands:
        if len(nsn) == 10 and nsn[:2] in ("10", "11", "12", "15"):
            kind, e = "mobile", "+20" + nsn
        elif len(nsn) in (8, 9):
            kind, e = "landline", "+20" + nsn
        elif 3 <= len(d) <= 6 and not d.startswith("0"):
            kind, e = "short_code", d
        else:
            kind, e = "", ""
        if e and e not in seen:
            seen.add(e)
            valid.append((raw, kind, e))
    if valid:
        # prefer the national-looking original string for display
        nat = p.get("nationalPhoneNumber") or valid[0][0]
        out.update(primary=nat, e164=valid[0][2], type=valid[0][1], all=" | ".join(v[2] for v in valid))
    elif cands:
        out.update(primary=cands[0][0], all=cands[0][0])
        out["flags"].append("phone_invalid_format")
    else:
        out["flags"].append("no_phone")
    return out


def split_bilingual(name):
    """'English name - الاسم العربي' -> (arabic, english) when it is cleanly two blocks, else None."""
    seq = []
    for t in name.split():
        core = re.sub(r"[^\w]", "", t)
        has_a, has_l = bool(re.search(r"[\u0600-\u06FF]", core)), bool(re.search(r"[A-Za-z]", core))
        if has_a and has_l:
            return None
        seq.append(("a" if has_a else "l" if has_l else "n", t))
    blocks = []
    for s, t in seq:
        if s == "n":
            if blocks:
                blocks[-1][1].append(t)
            else:
                blocks.append(["n", [t]])
        elif blocks and blocks[-1][0] in (s, "n"):
            blocks[-1][0] = s
            blocks[-1][1].append(t)
        else:
            blocks.append([s, [t]])
    if len(blocks) != 2 or {blocks[0][0], blocks[1][0]} != {"a", "l"}:
        return None
    clean = lambda ts: " ".join(ts).strip(" -–—|/،,.")
    texts = {b[0]: clean(b[1]) for b in blocks}
    if len(texts["a"]) < 3 or len(texts["l"]) < 3:
        return None
    return texts["a"], texts["l"]


def clean_district(raw):
    d = (raw or "").strip()
    m = re.match(r"^(مركز|قسم|markaz|qism|kism)\s+(.*)$", d, re.I)
    if m:
        return m.group(2).strip(), "markaz" if m.group(1).lower() in ("مركز", "markaz") else "qism"
    return d, ""


def component(comps, wanted):
    for c in comps or []:
        if any(t in c.get("types", []) for t in wanted):
            return c.get("longText") or c.get("shortText")
    return None


def resolve_governorate(p):
    for c in p.get("addressComponents") or []:
        if "administrative_area_level_1" in c.get("types", []):
            return match_alias(snorm(c.get("longText") or c.get("shortText"))), "component"
    g = match_alias(snorm(p.get("formattedAddress", "")))
    return (g, "address") if g else (None, "unresolved")


GENERIC_TOKENS = {"مستشفي", "hospital", "مركز", "center", "centre", "قسم", "شرطه", "police", "station", "نقطه",
                  "dept", "department", "اداره", "fire", "مطافي", "اسعاف", "ambulance", "هيئه", "point",
                  "ال", "al", "el", "of", "the", "and", "و"}


def core_name(sn):
    return " ".join(t for t in sn.split() if t not in GENERIC_TOKENS)


def name_similarity(a, b):
    """'exact' = same name once generic words are removed (safe to auto-merge);
    'partial' = one name contains the other / very close spelling (could be two real
    facilities, so it is only flagged for review, never deleted); None = different."""
    if a == b:
        return "exact"
    ca, cb = core_name(a), core_name(b)
    if not ca or not cb:
        return None
    ratio = SequenceMatcher(None, ca, cb).ratio()
    if ca == cb or ratio >= 0.92:
        return "exact"
    if (min(len(ca), len(cb)) >= 4 and (ca in cb or cb in ca)) or ratio >= 0.80:
        return "partial"
    return None


def script_of(s):
    a, l = bool(re.search(r"[\u0600-\u06FF]", s)), bool(re.search(r"[A-Za-z]", s))
    return "a" if a and not l else "l" if l and not a else "m"


# =============================================================================
# PHASE 2c - OpenStreetMap cross-check (tiled + cached + manual-file fallback)
# =============================================================================

def osm_cats(tags):
    cats = []
    if tags.get("amenity") == "hospital" or tags.get("healthcare") == "hospital":
        cats.append("hospital")
    if tags.get("amenity") == "police":
        cats.append("police")
    if tags.get("amenity") == "fire_station":
        cats.append("fire_station")
    if tags.get("emergency") == "ambulance_station" or tags.get("amenity") == "ambulance_station":
        cats.append("ambulance")
    return cats


def elements_to_features(elements):
    out, seen = [], set()
    for el in elements:
        ref = f"{el.get('type', 'node')}/{el.get('id')}"
        if ref in seen:
            continue
        lat = el.get("lat") or (el.get("center") or {}).get("lat")
        lon = el.get("lon") or (el.get("center") or {}).get("lon")
        tags = el.get("tags", {})
        cats = osm_cats(tags)
        if lat is None or lon is None or not cats:
            continue
        seen.add(ref)
        out.append({"ref": ref, "lat": lat, "lon": lon, "cats": cats,
                    "name": tags.get("name") or tags.get("name:ar") or tags.get("name:en") or ""})
    return out


def load_osm_file(path):
    """Accepts: our tile/cache format (list of features), Overpass JSON, or GeoJSON."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    if "elements" in data:
        return elements_to_features(data["elements"])
    feats = []
    for i, ft in enumerate(data.get("features", [])):
        g, props = ft.get("geometry") or {}, ft.get("properties") or {}
        coords = g.get("coordinates")
        if g.get("type") == "Point":
            lon, lat = coords
        elif g.get("type") == "Polygon":
            ring = coords[0]
            lon, lat = sum(c[0] for c in ring) / len(ring), sum(c[1] for c in ring) / len(ring)
        elif g.get("type") == "MultiPolygon":
            ring = coords[0][0]
            lon, lat = sum(c[0] for c in ring) / len(ring), sum(c[1] for c in ring) / len(ring)
        else:
            continue
        tags = props.get("tags", props)
        cats = osm_cats(tags)
        if cats:
            feats.append({"ref": str(ft.get("id", f"geojson/{i}")), "lat": lat, "lon": lon, "cats": cats,
                          "name": tags.get("name") or tags.get("name:ar") or tags.get("name:en") or ""})
    return feats


def fetch_osm_tile(i, j):
    """Download one tile of OSM features; None if every mirror failed."""
    s, w = i * OSM_TILE_DEG - OSM_TILE_MARGIN_DEG, j * OSM_TILE_DEG - OSM_TILE_MARGIN_DEG
    n, e = (i + 1) * OSM_TILE_DEG + OSM_TILE_MARGIN_DEG, (j + 1) * OSM_TILE_DEG + OSM_TILE_MARGIN_DEG
    bb = f"({s:.4f},{w:.4f},{n:.4f},{e:.4f})"
    q = (f'[out:json][timeout:180];(nwr["amenity"~"^(hospital|police|fire_station|ambulance_station)$"]{bb};'
         f'nwr["healthcare"="hospital"]{bb};nwr["emergency"="ambulance_station"]{bb};);out center tags;')
    for url in OVERPASS_URLS:
        for attempt in range(2):
            try:
                r = requests.post(url, data={"data": q}, timeout=200)
            except Exception as ex:
                print(f"  .. Overpass {url} failed: {ex}")
                time.sleep(3)
                continue
            if r.status_code == 200:
                try:
                    return elements_to_features(r.json().get("elements", []))
                except ValueError:
                    print(f"  .. Overpass {url} returned non-JSON")
            else:
                print(f"  .. Overpass {url} returned HTTP {r.status_code} for tile {i},{j}")
                if r.status_code in (429, 504):
                    time.sleep(10 * (attempt + 1))
                    continue
            break
    return None


def load_osm(points, osm_file=None, refresh=False):
    """Returns (features, failed_tile_keys). failed_tiles=None means 'no check at all'."""
    if osm_file:
        feats = load_osm_file(osm_file)
        print(f"[osm] loaded {len(feats)} features from {osm_file}")
        return feats, set()
    os.makedirs(OSM_DIR, exist_ok=True)
    tiles = sorted({(math.floor(lat / OSM_TILE_DEG), math.floor(lon / OSM_TILE_DEG)) for lat, lon in points})
    feats, failed = [], set()
    print(f"[osm] {len(tiles)} tiles to check ({OSM_TILE_DEG} deg each)")
    for k, (i, j) in enumerate(tiles, 1):
        path = os.path.join(OSM_DIR, f"tile_{i}_{j}.json")
        data = None
        if os.path.exists(path) and not refresh:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = fetch_osm_tile(i, j)
            if data is not None:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False)
                time.sleep(OSM_DELAY_SEC)
        if data is None:
            failed.add((i, j))
        else:
            feats.extend(data)
        if k % 10 == 0:
            print(f"  ... {k}/{len(tiles)} tiles")
    seen, uniq = set(), []
    for ft in feats:
        if ft["ref"] not in seen:
            seen.add(ft["ref"])
            uniq.append(ft)
    if failed:
        print(f"[osm] WARNING: {len(failed)} tiles could not be downloaded; points inside them stay needs_review. "
              f"Re-run --process-only later, or supply --osm-file.")
    print(f"[osm] {len(uniq)} OSM emergency features loaded")
    return uniq, failed


class OsmIndex:
    def __init__(self, feats):
        self.by_cat = {}
        for ft in feats:
            for c in ft["cats"]:
                self.by_cat.setdefault(c, []).append(ft)
        for c in self.by_cat:
            self.by_cat[c].sort(key=lambda f: f["lat"])
        self.lats = {c: [f["lat"] for f in v] for c, v in self.by_cat.items()}

    def nearest(self, cat, lat, lon):
        arr = self.by_cat.get(cat)
        if not arr:
            return None, None
        dlat = OSM_SEARCH_RADIUS_M / 111000.0
        lo, hi = bisect_left(self.lats[cat], lat - dlat), bisect_right(self.lats[cat], lat + dlat)
        best, bd = None, None
        for ft in arr[lo:hi]:
            d = haversine_m(lat, lon, ft["lat"], ft["lon"])
            if d <= OSM_SEARCH_RADIUS_M and (bd is None or d < bd):
                best, bd = ft, d
        return best, bd


# =============================================================================
# PHASE 2d - processing
# =============================================================================

BAD_PRIMARY = {"doctor", "dentist", "dental_clinic", "pharmacy", "drugstore", "medical_lab", "physiotherapist",
               "veterinary_care", "medical_clinic"}


def load_raw():
    by_id, order = {}, []
    if not os.path.exists(RAW_PATH):
        return []
    with open(RAW_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                p = json.loads(line)
            except json.JSONDecodeError:
                continue
            pid = p.get("id")
            if not pid:
                continue
            if pid not in by_id:
                p["_cats"] = [p.get("_cat")]
                by_id[pid] = p
                order.append(pid)
            elif p.get("_cat") not in by_id[pid]["_cats"]:
                by_id[pid]["_cats"].append(p.get("_cat"))
    return [by_id[i] for i in order]


def build_candidates(raw, categories_filter=None):
    rejected, unclear, cand = [], [], []

    def rej(p, reason):
        loc = p.get("location") or {}
        rejected.append({"place_id": p.get("id"), "found_under": ",".join(p.get("_cats") or []),
                         "name": (p.get("displayName") or {}).get("text", ""),
                         "latitude": loc.get("latitude"), "longitude": loc.get("longitude"),
                         "address": p.get("formattedAddress", ""), "reason": reason})

    for p in raw:
        name = ((p.get("displayName") or {}).get("text") or "").strip()
        loc = p.get("location") or {}
        lat, lon = loc.get("latitude"), loc.get("longitude")
        if not name:
            rej(p, "no_name"); continue
        if lat is None or lon is None:
            rej(p, "no_coordinates"); continue
        if p.get("businessStatus") == "CLOSED_PERMANENTLY":
            rej(p, "permanently_closed"); continue
        sn = snorm(name)
        tk = set(sn.split())
        if p.get("primaryType") in BAD_PRIMARY and not has_sub(sn, HOSP_SUB) and "hospital" in (p.get("_cats") or []) \
                and len(p["_cats"]) == 1:
            rej(p, f"google_primary_type:{p.get('primaryType')}"); continue
        cls = classify(p, sn, tk)
        if cls["decision"] == "reject":
            rej(p, cls["reason"]); continue
        if cls["decision"] == "unclear":
            unclear.append({"place_id": p.get("id"), "found_under": ",".join(p.get("_cats") or []),
                            "name": name, "latitude": lat, "longitude": lon,
                            "address": p.get("formattedAddress", ""), "google_primary_type": p.get("primaryType", ""),
                            "google_maps_uri": p.get("googleMapsUri", ""), "reason": cls["reason"]})
            continue
        gov, how = resolve_governorate(p)
        flags = list(cls["flags"])
        if how == "component" and gov is None:
            rej(p, "outside_target_governorates"); continue
        if gov is None:
            gov = p.get("_gov")
            flags.append("governorate_from_search_area")
        if p.get("businessStatus") == "CLOSED_TEMPORARILY":
            flags.append("closed_temporarily")
        cand.append({"p": p, "name": name, "sn": sn, "tk": tk, "lat": lat, "lon": lon, "gov": gov,
                     "cat": cls["cat"], "subtype": cls["subtype"], "operator": cls["operator"], "flags": flags})
    return cand, rejected, unclear


def dedupe(cand, rejected):
    """Per facility type: remove duplicates, flag shared pins / cross-language twins / co-location."""
    def rej(p, reason):
        loc = p.get("location") or {}
        rejected.append({"place_id": p.get("id"), "found_under": ",".join(p.get("_cats") or []),
                         "name": (p.get("displayName") or {}).get("text", ""),
                         "latitude": loc.get("latitude"), "longitude": loc.get("longitude"),
                         "address": p.get("formattedAddress", ""), "reason": reason})

    def richness(r):
        p = r["p"]
        return (bool(p.get("nationalPhoneNumber") or p.get("internationalPhoneNumber")), len(p.get("formattedAddress", "")))

    removed = set()
    sweep = max(DUP_RADIUS_M, SHARED_PIN_M, CROSS_LANG_DUP_M, COLOCATED_M) / 111000.0 * 1.2
    by_cat = {}
    for r in cand:
        by_cat.setdefault(r["cat"], []).append(r)
    for cat, items in by_cat.items():
        items.sort(key=lambda r: r["lat"])
        for i, a in enumerate(items):
            if a["p"]["id"] in removed:
                continue
            for j in range(i + 1, len(items)):
                b = items[j]
                if b["lat"] - a["lat"] > sweep:
                    break
                if b["p"]["id"] in removed:
                    continue
                d = haversine_m(a["lat"], a["lon"], b["lat"], b["lon"])
                sim = name_similarity(a["sn"], b["sn"])
                if d <= DUP_RADIUS_M and sim == "exact":
                    keep, drop = (a, b) if richness(a) >= richness(b) else (b, a)
                    removed.add(drop["p"]["id"])
                    rej(drop["p"], f"duplicate_of:{keep['p']['id']}")
                    if drop is a:
                        break
                    continue
                if d <= SHARED_PIN_M:
                    a["flags"].append("shared_pin"); b["flags"].append("shared_pin")
                if d <= DUP_RADIUS_M and sim == "partial":
                    a["flags"].append("possible_duplicate_nearby"); b["flags"].append("possible_duplicate_nearby")
                elif d <= CROSS_LANG_DUP_M and sim is None and {script_of(a["name"]), script_of(b["name"])} == {"a", "l"}:
                    a["flags"].append("possible_duplicate_other_language"); b["flags"].append("possible_duplicate_other_language")
    kept = [r for r in cand if r["p"]["id"] not in removed]
    hospitals = sorted([(r["lat"], r["lon"]) for r in kept if r["cat"] == "hospital"])
    hlats = [h[0] for h in hospitals]
    dl = COLOCATED_M / 111000.0
    for r in kept:
        if r["cat"] == "ambulance" and hospitals:
            lo, hi = bisect_left(hlats, r["lat"] - dl), bisect_right(hlats, r["lat"] + dl)
            if any(haversine_m(r["lat"], r["lon"], la, lo_) <= COLOCATED_M for la, lo_ in hospitals[lo:hi]):
                r["flags"].append("colocated_with_hospital")
    return kept


def make_rows(kept, osm_index, failed_tiles):
    rows = []
    kept.sort(key=lambda r: (r["gov"] or "", r["cat"], r["sn"]))
    for r in kept:
        p, cat = r["p"], r["cat"]
        cfg = CATEGORIES[cat]
        comps = p.get("addressComponents") or []
        district_raw = (component(comps, ["administrative_area_level_2"]) or component(comps, ["locality"])
                        or component(comps, ["sublocality", "sublocality_level_1"]) or "")
        district_clean, district_type = clean_district(district_raw)
        addr, plus, aflags = clean_address(p.get("formattedAddress", ""))
        ph = clean_phones(p)
        flags = ["existence_unverified"] + r["flags"] + aflags + ph["flags"]

        # --- OSM cross-check (same facility type only) ---
        tile = (math.floor(r["lat"] / OSM_TILE_DEG), math.floor(r["lon"] / OSM_TILE_DEG))
        notes = []
        o, od = (None, None)
        if osm_index is None or tile in failed_tiles:
            status = "needs_review"; notes.append("osm_check_unavailable")
        else:
            o, od = osm_index.nearest(cat, r["lat"], r["lon"])
            if o is not None and od <= OSM_CONFIRM_M and "shared_pin" not in r["flags"]:
                status = "cross_verified"
            else:
                status = "needs_review"
                notes.append(f"no OSM {cfg['label'].lower()} within {OSM_CONFIRM_M} m" +
                             (f" (nearest {od:.0f} m)" if o else f" (none within {OSM_SEARCH_RADIUS_M} m)"))
        if "shared_pin" in r["flags"]:
            notes.append("another differently-named place of the same type has almost the same pin")
        verified = status == "cross_verified"
        if not verified:
            flags.append("coordinates_need_review")

        # --- type-specific attributes ---
        if cat == "hospital":
            et, fcat, tags, rel, operator = hospital_attrs(r["sn"], r["tk"], r["subtype"])
        else:
            et, fcat, tags, rel = r["subtype"], "emergency_service", [], "not_applicable"
            operator = r["operator"] or "public"

        # --- names ---
        orig = r["name"]
        alt = ""
        fname = orig
        sp = split_bilingual(orig)
        if sp:
            fname, alt = sp
        material = [f for f in r["flags"] if f in ("closed_temporarily", "shared_pin", "governorate_from_search_area",
                                                   "name_lacks_hospital_word", "name_lacks_police_word",
                                                   "possible_duplicate_other_language", "possible_duplicate_nearby")]
        uniq_flags = list(dict.fromkeys(flags))
        rows.append({
            "facility_id": f"{cfg['prefix']}-{hashlib.sha1(p['id'].encode()).hexdigest()[:8]}",
            "facility_type": cat,
            "facility_subtype": r["subtype"],
            "facility_name": fname,
            "normalized_name": normalize_arabic(fname) if is_arabic(fname) else fname.lower(),
            "alternate_names": alt,
            "original_name": orig,
            "name_language": "ar" if is_arabic(fname) else "en",
            "name_is_generic": "TRUE" if not core_name(r["sn"]) else "FALSE",
            "governorate": r["gov"],
            "district": district_raw,
            "district_clean": district_clean,
            "district_type": district_type,
            "latitude": round(r["lat"], 7),
            "longitude": round(r["lon"], 7),
            "coordinate_status": "native_google",
            "coordinate_source": "Google Maps",
            "coord_uncertainty_km": 0.05 if verified else "",
            "entity_type": et,
            "facility_category": fcat,
            "specialty_tags": ";".join(tags),
            "maternal_relevance": rel,
            "operator_type": operator,
            "existence_status": "map_only_unverified",
            "confidence_level": "medium" if verified else "low",
            "confidence_rank": 2 if verified else 1,
            "has_official_source": "FALSE",
            "n_distinct_sources": 2 if verified else 1,
            "primary_source": "Google Maps",
            "sources": "Google Maps | OSM" if verified else "Google Maps",
            "address_clean": addr,
            "address_raw": p.get("formattedAddress", ""),
            "plus_code": plus,
            "address_inferred": "FALSE",
            "phone_primary": ph["primary"],
            "phone_e164": ph["e164"],
            "phone_all": ph["all"],
            "phone_type": ph["type"],
            "has_phone": "TRUE" if ph["e164"] else "FALSE",
            "business_status": p.get("businessStatus", ""),
            "review_flag": "FALSE" if (verified and not material) else "TRUE",
            "quality_flags": ";".join(uniq_flags) if uniq_flags else "none",
            "place_id": p["id"],
            "google_maps_uri": p.get("googleMapsUri", ""),
            "osm_nearest_m": round(od) if od is not None else "",
            "osm_nearest_name": o["name"] if o else "",
            "osm_ref": o["ref"] if o else "",
            "location_verification": status,
            "verification_notes": "; ".join(notes),
        })
    return rows


def write_csv(path, fieldnames, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


MAP_TEMPLATE = """<!doctype html><html><head><meta charset="utf-8"><title>Emergency facilities review</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>html,body,#map{height:100%;margin:0}.box{position:absolute;z-index:1000;top:10px;right:10px;background:#fff;
padding:10px 12px;font:13px system-ui;border-radius:6px;box-shadow:0 1px 6px #0004;max-width:270px}
label{display:block;margin:3px 0}.sw{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px;vertical-align:middle}</style>
</head><body><div id="map"></div><div class="box"><b>Emergency facilities review</b><div id="counts"></div><hr>
<div id="types"></div><hr>
<label><input type="checkbox" id="ok" checked> <span class="sw" style="background:#fff;border:3px solid #1b5e20"></span>cross_verified (green ring)</label>
<label><input type="checkbox" id="nr" checked> <span class="sw" style="background:#fff;border:1px dashed #666"></span>needs_review</label>
<label><input type="checkbox" id="osm"> <span class="sw" style="background:#9e9e9e"></span>OpenStreetMap features</label>
<div style="margin-top:6px;color:#555">Click a dot, open it in Google Maps and switch to satellite view to confirm the pin sits on the building.</div></div>
<script>
const DATA=__DATA__, OSM=__OSM__, COLORS=__COLORS__, LABELS=__LABELS__;
const map=L.map('map').setView([27.5,31.0],7);
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; OpenStreetMap contributors'}).addTo(map);
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const markers=DATA.map(d=>{const ok=d.v==='cross_verified';
 const m=L.circleMarker([d.lat,d.lon],{radius:7,color:ok?'#1b5e20':'#666',weight:ok?3:1,dashArray:ok?null:'2',fillColor:COLORS[d.t]||'#777',fillOpacity:.9});
 m.bindPopup('<b>'+esc(d.n)+'</b><br>'+esc(LABELS[d.t]||d.t)+(d.s?' / '+esc(d.s):'')+'<br>'+esc(d.g)+' - '+esc(d.d)+'<br>'+esc(d.a)+
  (d.p?'<br>'+esc(d.p):'')+'<br><i>'+esc(d.v)+'</i>'+(d.x?'<br>'+esc(d.x):'')+
  '<br><a target="_blank" href="'+esc(d.u||('https://www.google.com/maps/search/?api=1&query='+d.lat+','+d.lon))+'">Open in Google Maps</a>');
 return {m,d};});
const osmLayer=L.layerGroup();
OSM.forEach(o=>L.circleMarker([o.lat,o.lon],{radius:4,color:'#757575',fillColor:COLORS[o.cats[0]]||'#9e9e9e',fillOpacity:.5,weight:1})
 .bindPopup('OSM: '+esc(o.name)+'<br>'+esc(o.ref)).addTo(osmLayer));
const types=new Set(Object.keys(COLORS)); let okOn=true,nrOn=true;
function refresh(){let a=0,b=0;markers.forEach(({m,d})=>{const isOk=d.v==='cross_verified';
 const show=types.has(d.t)&&(isOk?okOn:nrOn);if(show){m.addTo(map);isOk?a++:b++;}else map.removeLayer(m);});
 document.getElementById('counts').textContent=a+' cross_verified, '+b+' needs_review shown';}
const tdiv=document.getElementById('types');
Object.keys(COLORS).forEach(t=>{const l=document.createElement('label');
 l.innerHTML='<input type="checkbox" checked> <span class="sw" style="background:'+COLORS[t]+'"></span>'+esc(LABELS[t]||t);
 l.firstChild.onchange=e=>{e.target.checked?types.add(t):types.delete(t);refresh();};tdiv.appendChild(l);});
document.getElementById('ok').onchange=e=>{okOn=e.target.checked;refresh();};
document.getElementById('nr').onchange=e=>{nrOn=e.target.checked;refresh();};
document.getElementById('osm').onchange=e=>e.target.checked?osmLayer.addTo(map):map.removeLayer(osmLayer);
refresh();
if(DATA.length){map.fitBounds(L.latLngBounds(DATA.map(d=>[d.lat,d.lon])).pad(.1));}
</script></body></html>"""


def write_review_map(rows, osm_feats):
    data = [{"n": r["facility_name"], "t": r["facility_type"], "s": r["facility_subtype"], "g": r["governorate"],
             "d": r["district_clean"] or r["district"], "a": r["address_clean"], "p": r["phone_e164"],
             "lat": r["latitude"], "lon": r["longitude"], "v": r["location_verification"],
             "x": r["verification_notes"], "u": r["google_maps_uri"]} for r in rows]
    colors = {c: v["color"] for c, v in CATEGORIES.items()}
    labels = {c: v["label"] for c, v in CATEGORIES.items()}
    dump = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    html = (MAP_TEMPLATE.replace("__DATA__", dump(data)).replace("__OSM__", dump(osm_feats or []))
            .replace("__COLORS__", dump(colors)).replace("__LABELS__", dump(labels)))
    with open(MAP_PATH, "w", encoding="utf-8") as f:
        f.write(html)


def run_processing(skip_osm=False, refresh_osm=False, osm_file=None):
    raw = load_raw()
    print(f"\n[process] {len(raw)} unique raw places")
    cand, rejected, unclear = build_candidates(raw)
    kept = dedupe(cand, rejected)

    osm_feats, failed, osm_index = None, set(), None
    if not skip_osm:
        pts = [(r["lat"], r["lon"]) for r in kept]
        osm_feats, failed = load_osm(pts, osm_file=osm_file, refresh=refresh_osm)
        osm_index = OsmIndex(osm_feats)
        if not osm_feats and failed and len(failed) >= max(1, len({(math.floor(a / OSM_TILE_DEG), math.floor(b / OSM_TILE_DEG)) for a, b in pts})):
            osm_index = None                      # every tile failed: nothing to compare against

    rows = make_rows(kept, osm_index, failed)
    write_csv(OUTPUT_PATH, CSV_COLUMNS, rows)
    write_csv(REJECTED_PATH, ["place_id", "found_under", "name", "latitude", "longitude", "address", "reason"], rejected)
    write_csv(UNCLEAR_PATH, ["place_id", "found_under", "name", "latitude", "longitude", "address",
                              "google_primary_type", "google_maps_uri", "reason"], unclear)
    review = [r for r in rows if r["location_verification"] != "cross_verified" or r["review_flag"] == "TRUE"]
    write_csv(REVIEW_PATH, CSV_COLUMNS, review)
    write_review_map(rows, osm_feats)

    ok = sum(1 for r in rows if r["location_verification"] == "cross_verified")
    print(f"\n=== RESULT ===\naccepted facilities : {len(rows)}")
    by_type = {}
    for r in rows:
        by_type.setdefault(r["facility_type"], [0, 0])
        by_type[r["facility_type"]][0] += 1
        by_type[r["facility_type"]][1] += r["location_verification"] == "cross_verified"
    for t, (n, v) in sorted(by_type.items()):
        print(f"  {t:13s}: {n:5d}  (cross_verified {v})")
    print(f"  cross_verified     : {ok}  (Google pin and OSM feature of the same type agree within {OSM_CONFIRM_M} m)"
          f"\n  needs_review       : {len(rows) - ok}  -> {REVIEW_PATH}"
          f"\nunclear names       : {len(unclear)}  -> {UNCLEAR_PATH}  (decide by hand)"
          f"\nrejected            : {len(rejected)}  -> {REJECTED_PATH}")
    reasons = {}
    for x in rejected:
        k = x["reason"].split(":")[0] + (":" + x["reason"].split(":")[1] if x["reason"].startswith("excluded") else "")
        reasons[k] = reasons.get(k, 0) + 1
    for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]):
        print(f"    {k}: {v}")
    per = {}
    for r in rows:
        per[r["governorate"]] = per.get(r["governorate"], 0) + 1
    print("per governorate     :", dict(sorted(per.items())))
    print(f"\nwrote {OUTPUT_PATH}, {REVIEW_PATH}, {UNCLEAR_PATH}, {REJECTED_PATH}, {MAP_PATH}")
    if osm_index is None and not skip_osm:
        print("[warning] OSM cross-check was unavailable, so every record is needs_review. Re-run with "
              "--process-only when Overpass is reachable, or pass --osm-file.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--governorate", action="append", help="limit to a governorate/area (repeatable)")
    ap.add_argument("--category", action="append", choices=list(CATEGORIES), help="limit to a facility type (repeatable)")
    ap.add_argument("--dry-run", action="store_true", help="estimate calls/cost only")
    ap.add_argument("--process-only", action="store_true", help="skip API calls; re-clean saved raw data")
    ap.add_argument("--skip-osm", action="store_true", help="skip the OpenStreetMap cross-check")
    ap.add_argument("--refresh-osm", action="store_true", help="re-download OSM tiles")
    ap.add_argument("--osm-file", help="use this OSM export (Overpass JSON / GeoJSON) instead of downloading")
    args = ap.parse_args()

    areas = [a for a in AREAS if a.get("enabled", True)]
    if args.governorate:
        wanted = {snorm(g) for g in args.governorate}
        areas = [a for a in AREAS if snorm(a["name"]) in wanted or snorm(a["gov"]) in wanted]
        if not areas:
            sys.exit(f"Unknown governorate(s). Choose from: {', '.join(a['name'] for a in AREAS)}")
    categories = args.category or list(CATEGORIES)

    if not args.process_only and not args.dry_run and not API_KEY:
        sys.exit("ERROR: set the GOOGLE_MAPS_API_KEY environment variable first.")
    load_spend()
    try:
        if not args.process_only:
            collect(areas, categories, dry_run=args.dry_run)
            if args.dry_run:
                return
        run_processing(args.skip_osm, args.refresh_osm, args.osm_file)
        print(f"\n[spend] estimated total so far: ${SPEND['estimated_usd']:.2f}")
    except (QuotaExhausted, BudgetExceeded) as e:
        print(f"\n{'=' * 70}\nSTOPPED: {e}\n{'=' * 70}")
        sys.exit(1)


if __name__ == "__main__":
    main()
