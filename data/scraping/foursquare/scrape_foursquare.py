#!/usr/bin/env python3
# extract cairo and giza emergency facilities from foursquare open source places (dt=2026-11-17)

import csv
import json
import os
import re
import unicodedata
from datetime import date

import duckdb

base_dir = os.path.dirname(os.path.abspath(__file__))
out_csv_path = os.path.join(base_dir, "foursquare_cairo_giza_emergency.csv")
summary_json_path = os.path.join(base_dir, "extraction_summary.json")

release_dt = "2026-11-17"
places_glob = f"hf://datasets/foursquare/fsq-os-places/release/dt={release_dt}/places/parquet/*.parquet"

# official foursquare category ids for the four emergency facility groups
hospital_cat_ids = {
    "4bf58dd8d48988d196941735",  # hospital
    "58daa1558bbb0b01f18ec1f7",  # hospital unit
    "63be6904847c3692a84b9bc0",  # children's hospital
    "4bf58dd8d48988d194941735",  # emergency room
    "56aa371be4b08b9a8d573526",  # urgent care center
    "4bf58dd8d48988d104941735",  # medical center
    "63be6904847c3692a84b9bbe",  # healthcare clinic
    "56aa371be4b08b9a8d5734ff",  # maternity clinic
    "63be6904847c3692a84b9bdf",  # women's health clinic
    "5f2c43a65b4c177b9a6dcc62",  # blood bank
    "52e81612bcbc57f1066b7a39",  # mental health clinic
    "4f4531b14b9074f6e4fb0103",  # medical lab
    "63be6904847c3692a84b9bb9",  # health and medicine
}

ambulance_cat_ids = {
    "63be6904847c3692a84b9bbd",  # ambulance service
    "63be6904847c3692a84b9ba5",  # rescue service
}

emergency_service_cat_id = "63be6904847c3692a84b9bbc"  # generic emergency service

fire_cat_ids = {
    "4bf58dd8d48988d12c941735",  # fire station
}

police_cat_ids = {
    "4bf58dd8d48988d12e941735",  # police station
    "63be6904847c3692a84b9ba3",  # law enforcement and public safety
}

all_target_cat_ids = hospital_cat_ids | ambulance_cat_ids | fire_cat_ids | police_cat_ids | {emergency_service_cat_id}

# arabic and english name patterns to catch misclassified emergency facilities
ambulance_re = re.compile(
    r"(إسعاف|اسعاف|الاسعاف|الإسعاف|ambulance|paramedic|\bems\b)", re.I
)
fire_re = re.compile(
    r"(إطفاء|اطفاء|مطافي|مطافئ|الحماية المدنية|حماية مدنية|fire station|fire department|civil protection|civil defense)",
    re.I,
)
police_re = re.compile(
    r"(قسم شرطة|قسم شرطه|مركز شرطة|مركز شرطه|نقطة شرطة|نقطه شرطه|مديرية أمن|مديرية امن|شرطة النجدة|النجدة|إدارة المرور|ادارة المرور|police station|police department|traffic police)",
    re.I,
)
hospital_re = re.compile(
    r"(مستشفى|مستشفي|مستوصف|طوارئ|عيادة|عياده|مركز طبي|مركز طبى|hospital|emergency room|urgent care|medical center|infirmary)",
    re.I,
)

# non-cairo/giza governorate hints to filter out border spillover
other_gov_hints = (
    "qalyubia", "qalyubiya", "qalyubiy", "kalubia", "banha", "benha", "shubra el kheima",
    "shobra el kheima", "qaha", "khanka", "qalyub", "obour", "el obour",
    "القليوبية", "القليوبيه", "بنها", "شبرا الخيمة", "شبرا الخيمه", "قليوب", "الخانكة", "العبور",
    "sharqia", "sharqiy", "sharkia", "10th of ramadan", "ashir min ramadan",
    "الشرقية", "الشرقيه", "العاشر من رمضان",
    "fayoum", "faiyum", "fayyum", "الفيوم",
    "beni suef", "bani suwayf", "بني سويف", "بنى سويف",
    "monufia", "menofia", "minufiy", "المنوفية", "المنوفيه",
    "suez", "suways", "السويس", "ismailia", "الإسماعيلية",
)

giza_hints = (
    "giza", "al jizah", "el giza", "6th of october", "6 of october", "sixth of october",
    "sheikh zayed", "dokki", "mohandessin", "mohandeseen", "agouza", "imbaba",
    "haram", "faisal", "bulaq al dakrur", "boulaq", "kerdasa", "badrashin",
    "ayat", "el saff", "atfih", "oseem", "abu el nomros", "hadayek al ahram",
    "smart village", "october",
    "الجيزة", "الجيزه", "السادس من أكتوبر", "6 أكتوبر", "الشيخ زايد", "الدقي",
    "المهندسين", "العجوزة", "إمبابة", "الهرم", "فيصل", "كرداسة", "البدرشين",
    "العياط", "الصف", "أطفيح", "أوسيم", "أبو النمرس", "حدائق الأهرام",
)

cairo_hints = (
    "cairo", "al qahirah", "el qahira", "nasr city", "maadi", "heliopolis",
    "new cairo", "fifth settlement", "tagamoa", "zamalek", "garden city",
    "downtown", "shubra", "helwan", "mokattam", "ain shams", "matariya",
    "zeitoun", "hadayek el kobba", "abbasiya", "sayeda zeinab", "manial",
    "badr city", "el shorouk", "shorouk", "madinaty", "rehab", "katameya",
    "new administrative capital", "15th of may", "torah", "basatin", "dar el salam",
    "القاهرة", "القاهره", "مدينة نصر", "المعادي", "مصر الجديدة", "القاهرة الجديدة",
    "التجمع", "الزمالك", "حلوان", "المقطم", "عين شمس", "المطرية", "الزيتون",
    "العباسية", "السيدة زينب", "المنيل", "بدر", "الشروق", "مدينتي", "الرحاب", "القطامية",
)


def strip_diacritics(text):
    # remove latin diacritics so transliterated governorate names match cleanly
    norm = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(ch for ch in norm if not unicodedata.combining(ch)).lower()


def classify_facility_type(name, cat_ids, cat_labels):
    # assign one of the four target emergency facility types
    cset = set(cat_ids or [])
    labels_txt = " ".join(str(x) for x in (cat_labels or [])).lower()

    # skip non-medical commercial services like locksmiths
    if "locksmith" in labels_txt:
        return ""
    if (cset & fire_cat_ids) or fire_re.search(name):
        return "fire_station"
    if (cset & ambulance_cat_ids) or (ambulance_re.search(name) and "neighborhood" not in labels_txt):
        return "ambulance_station"
    if (cset & police_cat_ids) or police_re.search(name):
        return "police_station"
    if (cset & hospital_cat_ids) or (emergency_service_cat_id in cset) or hospital_re.search(name):
        return "hospital_medical"
    return ""


def assign_governorate(lat, lon, region, locality, address):
    # classify facility into cairo or giza and exclude neighboring governorates
    text = strip_diacritics(f"{region or ''} {locality or ''} {address or ''}")

    for hint in other_gov_hints:
        if hint in text:
            return "OUTSIDE_CAIRO_GIZA"

    for hint in giza_hints:
        if hint in text:
            return "Giza"

    for hint in cairo_hints:
        if hint in text:
            return "Cairo"

    # geographic fallback using nile river longitude split inside greater cairo
    if lat > 30.18 and lon < 31.30:
        return "OUTSIDE_CAIRO_GIZA"
    if lat < 29.75:
        return "Giza"
    if lon < 31.225:
        return "Giza"
    return "Cairo"


def run_extraction():
    # query foursquare os places parquet files on hugging face via duckdb
    hf_token = os.environ.get("HF_TOKEN", "").strip()
    if not hf_token:
        raise RuntimeError("HF_TOKEN environment variable is required")

    con = duckdb.connect()
    con.execute(f"CREATE SECRET hf_tok (TYPE HUGGINGFACE, TOKEN '{hf_token}');")

    cat_list_sql = ", ".join(f"'{cid}'" for cid in sorted(all_target_cat_ids))
    query = f"""
    SELECT
        fsq_place_id,
        name,
        latitude,
        longitude,
        address,
        locality,
        region,
        postcode,
        country,
        tel,
        website,
        email,
        fsq_category_ids,
        fsq_category_labels,
        date_created,
        date_refreshed,
        date_closed,
        placemaker_url
    FROM '{places_glob}'
    WHERE country = 'EG'
      AND date_closed IS NULL
      AND latitude BETWEEN 29.20 AND 30.30
      AND longitude BETWEEN 30.65 AND 31.90
      AND (
          list_has_any(fsq_category_ids, [{cat_list_sql}])
          OR regexp_matches(
              lower(coalesce(name, '')),
              '(إسعاف|اسعاف|ambulance|إطفاء|اطفاء|مطافي|الحماية المدنية|fire station|قسم شرطة|قسم شرطه|مركز شرطة|مركز شرطه|نقطة شرطة|police station|مستشفى|مستشفي|hospital|emergency room|urgent care)'
          )
      )
    """

    print(f"querying foursquare os places ({release_dt}) for cairo and giza emergency facilities...")
    rows = con.execute(query).fetchall()
    cols = [d[0] for d in con.description]
    print(f"fetched {len(rows)} raw candidate rows from foursquare")

    today_str = date.today().isoformat()
    seen_ids = set()
    out_rows = []
    excluded_outside = 0
    counts_by_type = {}
    counts_by_gov = {}
    counts_matrix = {}

    for raw in rows:
        rec = dict(zip(cols, raw))
        fsq_id = str(rec.get("fsq_place_id") or "").strip()
        if not fsq_id or fsq_id in seen_ids:
            continue

        name = str(rec.get("name") or "").strip()
        lat = rec.get("latitude")
        lon = rec.get("longitude")
        if not name or lat is None or lon is None:
            continue

        cat_ids = rec.get("fsq_category_ids") or []
        cat_labels = rec.get("fsq_category_labels") or []
        ftype = classify_facility_type(name, cat_ids, cat_labels)
        if not ftype:
            continue

        gov = assign_governorate(
            float(lat),
            float(lon),
            rec.get("region"),
            rec.get("locality"),
            rec.get("address"),
        )
        if gov == "OUTSIDE_CAIRO_GIZA":
            excluded_outside += 1
            continue

        seen_ids.add(fsq_id)
        counts_by_type[ftype] = counts_by_type.get(ftype, 0) + 1
        counts_by_gov[gov] = counts_by_gov.get(gov, 0) + 1
        counts_matrix.setdefault(gov, {})
        counts_matrix[gov][ftype] = counts_matrix[gov].get(ftype, 0) + 1

        out_rows.append({
            "fsq_place_id": fsq_id,
            "facility_name_original": name,
            "facility_type": ftype,
            "fsq_category_labels": " | ".join(str(x) for x in cat_labels),
            "fsq_category_ids": " | ".join(str(x) for x in cat_ids),
            "governorate": gov,
            "locality": str(rec.get("locality") or "").strip(),
            "region_raw": str(rec.get("region") or "").strip(),
            "address": str(rec.get("address") or "").strip(),
            "postcode": str(rec.get("postcode") or "").strip(),
            "latitude": f"{float(lat):.6f}",
            "longitude": f"{float(lon):.6f}",
            "phone": str(rec.get("tel") or "").strip(),
            "website": str(rec.get("website") or "").strip(),
            "email": str(rec.get("email") or "").strip(),
            "coordinate_source": "Foursquare_OS_Places",
            "source_url": str(rec.get("placemaker_url") or f"https://foursquare.com/v/{fsq_id}").strip(),
            "date_created": str(rec.get("date_created") or "").strip(),
            "date_refreshed": str(rec.get("date_refreshed") or "").strip(),
            "collection_date": today_str,
        })

    # sort deterministically by governorate, facility_type, facility_name_original
    out_rows.sort(key=lambda r: (r["governorate"], r["facility_type"], r["facility_name_original"]))

    os.makedirs(base_dir, exist_ok=True)
    if out_rows:
        with open(out_csv_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
            writer.writeheader()
            writer.writerows(out_rows)

    summary = {
        "source": "Foursquare Open Source Places (Hugging Face)",
        "release_dt": release_dt,
        "collection_date": today_str,
        "total_extracted": len(out_rows),
        "excluded_border_spillover": excluded_outside,
        "counts_by_facility_type": counts_by_type,
        "counts_by_governorate": counts_by_gov,
        "counts_by_governorate_and_type": counts_matrix,
    }
    with open(summary_json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"wrote {len(out_rows)} cairo and giza emergency facilities to {out_csv_path}")
    print(f"excluded {excluded_outside} neighboring governorate spillover rows")
    print("summary:")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run_extraction()
