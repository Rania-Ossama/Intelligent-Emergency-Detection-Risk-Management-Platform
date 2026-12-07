"""
Step 0 - Extract health + emergency facilities from the Egypt OSM PBF.

Everything is pulled in ONE pass and written to ONE merged file. Every row gets:

  facility_type    specific type (hospital, clinic, pharmacy, ambulance_station,
                   fire_station, police, rescue_station, coast_guard, lifeguard,
                   mountain_rescue, ses_station, disaster_help_point,
                   assembly_point, emergency_ward_entrance, emergency_phone,
                   defibrillator, ...)
  facility_group   medical | emergency_service | emergency_equipment

Optional --include-equipment also pulls fire hydrants, fire extinguishers,
first-aid kits, life rings, water tanks and sirens. These are infrastructure
rather than facilities and are very numerous, so they are off by default.

Usage
-----
  python facilities_extractor.py
(PBF is read from the OSM folder and results go to the OSM "data" folder; override with --pbf / --output)
"""
import argparse
import json
import logging
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import pandas as pd

from pyrosm import OSM
from shapely import make_valid


# ============================================================
# PATHS
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
OSM_DIR = Path(r"D:\Intelligent-Emergency-Detection-Risk-Management-Platform\data\scraping\OSM")
DEFAULT_PBF = OSM_DIR / "egypt-261103.osm.pbf"
DEFAULT_OUTPUT = OSM_DIR / "data"
OUTPUT_STEM = "egypt_health_emergency"   # -> egypt_health_emergency.csv / .parquet


# ============================================================
# CONFIGURATION
# ============================================================

# Broad Egypt bounding box (generous; not a replacement for the real boundary).
EGYPT_BBOX = {
    "min_lon": 24.0,
    "max_lon": 38.0,
    "min_lat": 21.0,
    "max_lat": 32.5,
}

# ---- medical (unchanged from the previous version, minus ambulance) ------ #
MEDICAL_FILTER = {
    "healthcare": True,
    "amenity": [
        "hospital", "clinic", "doctors", "dentist", "pharmacy",
        "blood_bank", "nursing_home", "health_post",
    ],
    "shop": ["chemist", "medical_supply", "optician", "hearing_aids"],
    "office": ["physician", "therapist"],
}

# ---- emergency: amenity=* values ----------------------------------------- #
# ambulance_station / rescue_station / coast_guard are older tagging styles
# that are still common, so we keep them next to the `emergency=*` ones.
EMERGENCY_AMENITY_VALUES = [
    "ambulance_station",
    "fire_station",
    "police",
    "rescue_station",
    "coast_guard",
]

# ---- emergency: emergency=* values (facilities and points of help) ------- #
EMERGENCY_FACILITY_VALUES = [
    "ambulance_station",
    "fire_station",
    "rescue_station",
    "coast_guard",
    "lifeguard",
    "water_rescue",
    "mountain_rescue",
    "ses_station",              # civil-protection / state emergency service
    "disaster_help_point",
    "assembly_point",
    "emergency_ward_entrance",  # entrance to a hospital's ER (useful for routing)
    "phone",                    # roadside / public emergency phones
    "defibrillator",            # AED locations
]

# ---- emergency: equipment (only with --include-equipment) ---------------- #
EMERGENCY_EQUIPMENT_VALUES = [
    "fire_hydrant",
    "fire_extinguisher",
    "fire_hose",
    "first_aid_kit",
    "life_ring",
    "water_tank",
    "siren",
]

# amenity=* value  -> facility_type
AMENITY_EMERGENCY_TYPE = {v: v for v in EMERGENCY_AMENITY_VALUES}

# emergency=* value -> facility_type
EMERGENCY_TAG_TYPE = {v: v for v in EMERGENCY_FACILITY_VALUES + EMERGENCY_EQUIPMENT_VALUES}
EMERGENCY_TAG_TYPE["phone"] = "emergency_phone"

EQUIPMENT_TYPES = {
    "defibrillator", "fire_hydrant", "fire_extinguisher", "fire_hose",
    "first_aid_kit", "life_ring", "water_tank", "siren",
}
EMERGENCY_SERVICE_TYPES = (
    set(AMENITY_EMERGENCY_TYPE.values())
    | {EMERGENCY_TAG_TYPE[v] for v in EMERGENCY_FACILITY_VALUES}
) - EQUIPMENT_TYPES


def build_filter(include_equipment=False):
    """Merge the medical and emergency filters (pyrosm combines keys with OR)."""
    merged = {k: (v if v is True else list(v)) for k, v in MEDICAL_FILTER.items()}

    def add(key, values):
        if merged.get(key) is True:
            return
        merged.setdefault(key, [])
        for v in values:
            if v not in merged[key]:
                merged[key].append(v)

    add("amenity", EMERGENCY_AMENITY_VALUES)
    emergency_values = list(EMERGENCY_FACILITY_VALUES)
    if include_equipment:
        emergency_values += EMERGENCY_EQUIPMENT_VALUES
    add("emergency", emergency_values)
    return merged


# Common OSM tags exposed as convenient CSV columns. Everything else stays in all_tags.
TAG_COLUMN_MAP = {
    "name": "name",
    "name:en": "name_en",
    "name:ar": "name_ar",
    "official_name": "official_name",
    "short_name": "short_name",

    "brand": "brand",
    "operator": "operator",
    "operator:type": "operator_type",
    "network": "network",
    "ref": "ref",

    "phone": "phone",
    "contact:phone": "contact_phone",
    "email": "email",
    "contact:email": "contact_email",
    "website": "website",
    "contact:website": "contact_website",
    "fax": "fax",

    "addr:full": "addr_full",
    "addr:street": "addr_street",
    "addr:housenumber": "addr_housenumber",
    "addr:city": "addr_city",
    "addr:suburb": "addr_suburb",
    "addr:district": "addr_district",
    "addr:postcode": "addr_postcode",
    "addr:state": "addr_state",
    "addr:country": "addr_country",

    "beds": "beds",
    "staff_count": "staff_count",
    "emergency": "emergency",
    "wheelchair": "wheelchair",
    "opening_hours": "opening_hours",

    "healthcare:speciality": "healthcare_speciality",
    "healthcare:specialty": "healthcare_specialty",

    "ownership": "ownership",
    "level": "level",
    "access": "access",
    "fee": "fee",
    "dispensing": "dispensing",

    "building": "building",
    "description": "description",
    "note": "note",
    "source": "source",
}

STRUCTURAL_COLUMNS = {
    "id", "osm_id", "osm_type", "timestamp", "version",
    "changeset", "tags", "geometry",
}


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def is_missing(value):
    """Safely check whether a value is missing."""
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def parse_tags(row):
    """
    Recover the complete tag dictionary.

    Pyrosm may return some requested/filter tags as separate columns and the
    remaining tags in the 'tags' column. We combine both.
    """
    tags = {}

    raw_tags = row.get("tags")

    if isinstance(raw_tags, dict):
        tags.update(raw_tags)
    elif isinstance(raw_tags, str):
        try:
            parsed = json.loads(raw_tags)
            if isinstance(parsed, dict):
                tags.update(parsed)
        except json.JSONDecodeError:
            pass

    for key, value in row.items():
        if key in STRUCTURAL_COLUMNS:
            continue
        if is_missing(value):
            continue
        tags.setdefault(str(key), str(value))

    return {str(k): str(v) for k, v in tags.items() if v is not None}


def classify_facility(tags):
    """
    Create a normalized facility type.

    Emergency services are checked first, then the medical classification.
    The original OSM tags remain untouched in all_tags.
    """
    healthcare = tags.get("healthcare")
    amenity = (tags.get("amenity") or "").lower()
    emergency = (tags.get("emergency") or "").lower()
    shop = tags.get("shop")
    office = tags.get("office")

    # ---- emergency services / points of help ----
    if amenity in AMENITY_EMERGENCY_TYPE:
        return AMENITY_EMERGENCY_TYPE[amenity]
    if emergency in EMERGENCY_TAG_TYPE:          # 'yes' / 'no' on hospitals is ignored
        return EMERGENCY_TAG_TYPE[emergency]

    # ---- medical ----
    if healthcare and healthcare.lower() not in {"yes", "no"}:
        return healthcare.lower()

    amenity_mapping = {
        "doctors": "doctor",
        "dentist": "dentist",
        "hospital": "hospital",
        "clinic": "clinic",
        "pharmacy": "pharmacy",
        "blood_bank": "blood_bank",
        "nursing_home": "nursing_home",
        "health_post": "health_post",
    }
    if amenity in amenity_mapping:
        return amenity_mapping[amenity]

    shop_mapping = {
        "chemist": "pharmacy",
        "medical_supply": "medical_supply",
        "optician": "optician",
        "hearing_aids": "hearing_aids",
    }
    if shop in shop_mapping:
        return shop_mapping[shop]

    if office:
        return office

    if healthcare:
        return "unclassified_healthcare"

    return "unclassified_medical"


def facility_group_of(facility_type):
    if facility_type in EQUIPMENT_TYPES:
        return "emergency_equipment"
    if facility_type in EMERGENCY_SERVICE_TYPES:
        return "emergency_service"
    return "medical"


def facility_type_source(tags, facility_type):
    if facility_type in AMENITY_EMERGENCY_TYPE.values() and (tags.get("amenity") or "").lower() in AMENITY_EMERGENCY_TYPE:
        return "amenity"
    if (tags.get("emergency") or "").lower() in EMERGENCY_TAG_TYPE and facility_group_of(facility_type) != "medical":
        return "emergency"
    if tags.get("healthcare"):
        return "healthcare"
    if tags.get("amenity"):
        return "amenity"
    if tags.get("shop"):
        return "shop"
    if tags.get("office"):
        return "office"
    return "other"


def repair_geometry(geometry):
    """Return a valid geometry when possible (original WKT is kept separately)."""
    if geometry is None or geometry.is_empty:
        return geometry, False, False

    original_valid = geometry.is_valid
    if original_valid:
        return geometry, True, False

    try:
        repaired = make_valid(geometry)
        if repaired is not None and not repaired.is_empty:
            return repaired, False, True
    except Exception:
        pass

    return geometry, False, False


def get_coordinates(geometry):
    """Points keep their coordinates; other geometries use representative_point()."""
    if geometry is None or geometry.is_empty:
        return None, None, "unavailable"

    try:
        if geometry.geom_type == "Point":
            point = geometry
            source = "original_point"
        else:
            point = geometry.representative_point()
            source = "representative_point"
        return point.y, point.x, source
    except Exception:
        return None, None, "unavailable"


def validate_coordinates(latitude, longitude):
    """Validate coordinate ranges and approximate Egypt location."""
    if latitude is None or longitude is None:
        return False, None, "Missing coordinates"

    if not (-90 <= latitude <= 90):
        return False, False, "Invalid latitude"

    if not (-180 <= longitude <= 180):
        return False, False, "Invalid longitude"

    inside_bbox = (
        EGYPT_BBOX["min_lon"] <= longitude <= EGYPT_BBOX["max_lon"]
        and EGYPT_BBOX["min_lat"] <= latitude <= EGYPT_BBOX["max_lat"]
    )

    if not inside_bbox:
        return True, False, "Outside approximate Egypt bounding box"

    return True, True, ""


def get_osm_timestamp(value):
    """Convert OSM timestamps to UTC pandas timestamps."""
    if is_missing(value):
        return pd.NaT
    return pd.to_datetime(value, utc=True, errors="coerce")


# ============================================================
# PROCESS FACILITIES
# ============================================================

def process_facilities(raw_gdf):

    if raw_gdf is None or raw_gdf.empty:
        raise RuntimeError("No facilities were found in the PBF file.")

    logger.info("Raw extracted objects: %s", len(raw_gdf))

    records = []
    geometries = []

    for _, row in raw_gdf.iterrows():

        tags = parse_tags(row)

        original_geometry = row.get("geometry")

        if original_geometry is None:
            original_wkt = None
            geometry_type = None
        else:
            original_wkt = original_geometry.wkt
            geometry_type = original_geometry.geom_type

        geometry, original_valid, repaired = repair_geometry(original_geometry)

        latitude, longitude, coordinate_source = get_coordinates(geometry)

        coordinate_valid, inside_bbox, coordinate_note = validate_coordinates(
            latitude, longitude
        )

        version = row.get("version")
        timestamp = get_osm_timestamp(row.get("timestamp"))

        try:
            version = int(version) if not is_missing(version) else None
        except (TypeError, ValueError):
            version = None

        # The creation time is only known from a current version 1.
        created_at = timestamp if version == 1 else pd.NaT

        osm_id = row.get("id", row.get("osm_id"))
        osm_type = row.get("osm_type")

        try:
            osm_id = int(osm_id)
        except (TypeError, ValueError):
            osm_id = None

        facility_type = classify_facility(tags)
        group = facility_group_of(facility_type)

        notes = []

        if not coordinate_valid:
            notes.append("Invalid or missing coordinates")

        if inside_bbox is False:
            notes.append("Outside approximate Egypt bounding box")

        if not original_valid and repaired:
            notes.append("Geometry repaired")

        if not original_valid and not repaired:
            notes.append("Invalid geometry could not be repaired")

        # equipment (AEDs, hydrants ...) is almost never named
        if not tags.get("name") and group != "emergency_equipment":
            notes.append("Missing facility name")

        record = {
            "osm_id": osm_id,
            "osm_type": osm_type,

            "osm_version": version,
            "osm_changeset": row.get("changeset"),

            "osm_created_at": created_at,
            "osm_last_edited_at": timestamp,

            "facility_type": facility_type,
            "facility_group": group,
            "facility_type_source": facility_type_source(tags, facility_type),

            "latitude": latitude,
            "longitude": longitude,

            "geometry_type": geometry_type,
            "geometry_original_wkt": original_wkt,

            "coordinate_source": coordinate_source,
            "coordinate_valid": coordinate_valid,
            "inside_egypt_bbox": inside_bbox,

            "geometry_valid_original": original_valid,
            "geometry_repaired": repaired,

            "validation_notes": "; ".join(notes),

            "all_tags": json.dumps(tags, ensure_ascii=False, sort_keys=True),

            "extraction_date": datetime.now(timezone.utc).isoformat(),
        }

        for osm_tag, output_column in TAG_COLUMN_MAP.items():
            record[output_column] = tags.get(osm_tag)

        records.append(record)
        geometries.append(geometry)

    result = gpd.GeoDataFrame(records, geometry=geometries, crs="EPSG:4326")

    # Remove only exact duplicate OSM objects. Different OSM objects are kept
    # even if they overlap.
    before = len(result)
    result = result.drop_duplicates(
        subset=["osm_type", "osm_id"], keep="last"
    ).reset_index(drop=True)

    logger.info("Removed %s duplicate OSM object IDs.", before - len(result))

    return result


# ============================================================
# EXPORT
# ============================================================

def export_results(gdf, output_dir):

    output_dir.mkdir(parents=True, exist_ok=True)

    parquet_path = output_dir / f"{OUTPUT_STEM}.parquet"
    csv_path = output_dir / f"{OUTPUT_STEM}.csv"
    issues_path = output_dir / f"{OUTPUT_STEM}_validation_issues.csv"
    report_path = output_dir / f"{OUTPUT_STEM}_extraction_report.json"

    logger.info("Writing GeoParquet...")
    gdf.to_parquet(parquet_path, index=False)

    logger.info("Writing CSV...")
    csv_df = pd.DataFrame(gdf.drop(columns="geometry"))
    csv_df["geometry_wkt"] = gdf.geometry.to_wkt()
    csv_df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    issues = gdf[
        (~gdf["coordinate_valid"])
        | (gdf["inside_egypt_bbox"] == False)
        | (~gdf["geometry_valid_original"])
    ].copy()
    issues_df = pd.DataFrame(issues.drop(columns="geometry"))
    issues_df["geometry_wkt"] = issues.geometry.to_wkt()
    issues_df.to_csv(issues_path, index=False, encoding="utf-8-sig")

    tag_counter = Counter()
    for raw_tags in gdf["all_tags"].dropna():
        try:
            tag_counter.update(json.loads(raw_tags).keys())
        except (TypeError, json.JSONDecodeError):
            continue

    report = {
        "extraction_date": datetime.now(timezone.utc).isoformat(),
        "total_facilities": len(gdf),
        "facility_group_counts": {
            str(k): int(v) for k, v in gdf["facility_group"].value_counts().items()
        },
        "facility_type_counts": {
            str(k): int(v) for k, v in gdf["facility_type"].value_counts().items()
        },
        "osm_type_counts": {
            str(k): int(v) for k, v in gdf["osm_type"].value_counts().items()
        },
        "valid_coordinates": int(gdf["coordinate_valid"].sum()),
        "outside_egypt_bbox": int((gdf["inside_egypt_bbox"] == False).sum()),
        "repaired_geometries": int(gdf["geometry_repaired"].sum()),
        "missing_names": int(gdf["name"].isna().sum()),
        "most_common_osm_tags": tag_counter.most_common(50),
        "output_files": [parquet_path.name, csv_path.name, issues_path.name],
    }

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=4, default=str)

    logger.info("Extraction completed.")
    logger.info("Total facilities: %s", len(gdf))
    for k, v in gdf["facility_group"].value_counts().items():
        logger.info("  %-22s %s", k, v)
    logger.info("CSV: %s", csv_path)
    logger.info("GeoParquet: %s", parquet_path)
    logger.info("Issues: %s", issues_path)
    logger.info("Report: %s", report_path)


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Extract medical + emergency facilities from an Egypt OSM PBF."
    )
    parser.add_argument("--pbf", default=str(DEFAULT_PBF),
                        help="Path to the Egypt .osm.pbf")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Output directory")
    parser.add_argument("--include-equipment", action="store_true",
                        help="also extract hydrants, extinguishers, first-aid kits, "
                             "life rings, water tanks and sirens (very numerous)")
    args = parser.parse_args()

    pbf_path = Path(args.pbf)
    output_dir = Path(args.output)

    if not pbf_path.exists():
        raise FileNotFoundError(f"PBF file not found: {pbf_path}")

    custom_filter = build_filter(args.include_equipment)
    logger.info("Filter: %s", json.dumps(custom_filter, ensure_ascii=False))
    logger.info("Reading PBF: %s", pbf_path)
    logger.info("This may take some time for the full Egypt extract.")

    osm = OSM(
        str(pbf_path),
        keep_metadata=True,
        complete_relations=True,
        engine="out_of_core",
    )

    logger.info("Extracting medical + emergency objects...")

    raw_gdf = osm.get_data_by_custom_criteria(
        custom_filter=custom_filter,
        keep_nodes=True,
        keep_ways=True,
        keep_relations=True,
        tags_as_columns=[],
        keep_other_tags=True,
    )

    logger.info("Processing extracted objects...")
    facilities = process_facilities(raw_gdf)

    logger.info("Exporting results...")
    export_results(facilities, output_dir)


if __name__ == "__main__":
    main()
