"""
Load facilities from a CSV file into the database (safe to run again: existing rows are updated).

    python manage.py import_facilities data/emergency_facilities.csv
    python manage.py import_facilities data/emergency_facilities.csv --dry-run
    python manage.py import_facilities data/osm_export.csv --source osm

Works with the new emergency_facilities.csv AND the older hospital CSV (hospital_name / hospital_id columns).
A row is matched to an existing facility by place_id, then facility_code, then (name + coordinates).
"""
import csv
import os
from datetime import datetime, timezone

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from hospitals.models import Facility

EGYPT_LAT = (21.5, 31.9)
EGYPT_LON = (24.0, 37.0)
VALID_TYPES = {c for c, _ in Facility.FacilityType.choices}


def first(row, *names, default=""):
    """Value of the first column that exists and is not empty."""
    for n in names:
        v = (row.get(n) or "").strip()
        if v:
            return v
    return default


def row_to_fields(row):
    """Pure function: one CSV row -> (fields dict, error string or None). Easy to unit-test."""
    name = first(row, "facility_name", "hospital_name", "name")
    if not name:
        return None, "no_name"
    try:
        lat = float(first(row, "latitude"))
        lon = float(first(row, "longitude"))
    except ValueError:
        return None, "bad_coordinates"
    if not (EGYPT_LAT[0] <= lat <= EGYPT_LAT[1] and EGYPT_LON[0] <= lon <= EGYPT_LON[1]):
        return None, "outside_egypt"
    ftype = first(row, "facility_type", default="hospital")
    if ftype not in VALID_TYPES:
        return None, f"unknown_type:{ftype}"

    tags = [t for t in first(row, "specialty_tags").split(";") if t]
    status = first(row, "business_status")
    verification = first(row, "location_verification")
    fields = {
        "facility_code": first(row, "facility_id", "hospital_id") or None,
        "place_id": first(row, "place_id") or None,
        "osm_ref": first(row, "osm_ref"),
        "facility_type": ftype,
        "facility_subtype": first(row, "facility_subtype"),
        "name": name[:255],
        "alternate_names": first(row, "alternate_names")[:255],
        "governorate": first(row, "governorate"),
        "district": first(row, "district_clean", "district")[:100],
        "address": first(row, "address_clean", "address"),
        "latitude": lat,
        "longitude": lon,
        "phone": first(row, "phone_e164", "phone_primary", "phone")[:32],
        "phone_all": first(row, "phone_all")[:255],
        "google_maps_uri": first(row, "google_maps_uri")[:500],
        "facility_category": first(row, "facility_category"),
        "operator_type": first(row, "operator_type"),
        "specialty_tags": tags,
        "maternal_relevance": first(row, "maternal_relevance"),
        "location_verification": verification,
        "confidence_level": first(row, "confidence_level"),
        "quality_flags": first(row, "quality_flags"),
        "is_verified": verification == "cross_verified",
        "is_active": status not in ("CLOSED_TEMPORARILY", "CLOSED_PERMANENTLY"),
    }
    return fields, None


def find_existing(fields):
    if fields["place_id"]:
        found = Facility.objects.filter(place_id=fields["place_id"]).first()
        if found:
            return found
    if fields["facility_code"]:
        found = Facility.objects.filter(facility_code=fields["facility_code"]).first()
        if found:
            return found
    return Facility.objects.filter(
        name=fields["name"], latitude=fields["latitude"], longitude=fields["longitude"]
    ).first()


class Command(BaseCommand):
    help = "Import facilities from a CSV file (creates new rows, updates existing ones)."

    def add_arguments(self, parser):
        parser.add_argument("csv_path", help="path to the CSV file, e.g. data/emergency_facilities.csv")
        parser.add_argument("--source", choices=[c for c, _ in Facility.Source.choices],
                            default=Facility.Source.GOOGLE_PLACES, help="where the data came from (default: google_places)")
        parser.add_argument("--dry-run", action="store_true", help="read and validate only; change nothing")

    def handle(self, *args, **opts):
        path = opts["csv_path"]
        if not os.path.exists(path):
            raise CommandError(f"File not found: {path}")
        retrieved = datetime.fromtimestamp(os.path.getmtime(path), tz=timezone.utc)

        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            cols = set(reader.fieldnames or [])
            if not ({"latitude", "longitude"} <= cols and (cols & {"facility_name", "hospital_name", "name"})):
                raise CommandError("CSV needs at least: a name column (facility_name/hospital_name/name), latitude, longitude.")
            rows = list(reader)

        created = updated = verified = 0
        skipped = {}
        with transaction.atomic():
            for row in rows:
                fields, err = row_to_fields(row)
                if err:
                    key = err.split(":")[0] + (":" + err.split(":")[1] if err.startswith("unknown_type") else "")
                    skipped[key] = skipped.get(key, 0) + 1
                    continue
                fields["source"] = opts["source"]
                fields["source_retrieved_at"] = retrieved
                verified += fields["is_verified"]
                if opts["dry_run"]:
                    continue
                existing = find_existing(fields)
                if existing:
                    for k, v in fields.items():
                        setattr(existing, k, v)
                    existing.save()
                    updated += 1
                else:
                    Facility.objects.create(**fields)
                    created += 1
            if opts["dry_run"]:
                transaction.set_rollback(True)

        ok = len(rows) - sum(skipped.values())
        self.stdout.write(self.style.SUCCESS(
            f"{'[dry run] ' if opts['dry_run'] else ''}{len(rows)} rows read: {ok} valid "
            f"({created} created, {updated} updated), {sum(skipped.values())} skipped, {verified} verified."
        ))
        for reason, n in sorted(skipped.items(), key=lambda kv: -kv[1]):
            self.stdout.write(f"  skipped {n:5d}  {reason}")
        if opts["source"] == Facility.Source.GOOGLE_PLACES:
            self.stdout.write(self.style.WARNING(
                "Note: Google-sourced coordinates may only be cached for 30 days under Google's terms - see docs/DATABASE.md."))
