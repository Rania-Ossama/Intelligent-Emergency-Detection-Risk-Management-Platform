import csv
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import override_settings
from rest_framework.test import APITestCase

from .management.commands.import_facilities import row_to_fields
from .models import Facility
from .repositories import get_facilities_near, get_hospital_by_id
from .services import calculate_distance
from .testing import create_demo_hospitals

DOWNTOWN = {"latitude": 30.0444, "longitude": 31.2357}
URL = "/api/v1/hospitals/nearby/"


class HospitalTests(APITestCase):
    """The original tests, now running against real database rows instead of mock data."""

    @classmethod
    def setUpTestData(cls):
        cls.h = create_demo_hospitals()

    def test_same_location_distance(self):
        self.assertAlmostEqual(calculate_distance(30.0444, 31.2357, 30.0444, 31.2357), 0)

    def test_repository(self):
        hospital = get_hospital_by_id(self.h["B"].id)
        self.assertEqual(hospital["id"], self.h["B"].id)
        self.assertEqual(hospital["name"], "Demo Hospital B")
        # the contract the README requires
        for key in ("id", "name", "address", "latitude", "longitude", "phone"):
            self.assertIn(key, hospital)
        self.assertIsNone(hospital["phone"])           # blank phone is still returned as null

    def test_nearby_hospitals(self):
        response = self.client.post(URL, {**DOWNTOWN, "radius_km": 5}, format="json")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["count"], 4)             # Maadi is ~9 km away
        self.assertEqual(data["data_source"], "database")
        distances = [h["distance_km"] for h in data["hospitals"]]
        self.assertEqual(distances, sorted(distances))
        self.assertTrue(all(d <= 5 for d in distances))

    def test_invalid_coordinates(self):
        response = self.client.post(URL, {"latitude": 150, "longitude": 31.2357}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_invalid_radius(self):
        response = self.client.post(URL, {**DOWNTOWN, "radius_km": -5}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_no_nearby_hospitals(self):
        response = self.client.post(URL, {"latitude": 0, "longitude": 0, "radius_km": 5}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 0)

    def test_hospital_details(self):
        response = self.client.get(f"/api/v1/hospitals/{self.h['B'].id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data_source"], "database")

    def test_hospital_not_found(self):
        response = self.client.get("/api/v1/hospitals/99999999/")
        self.assertEqual(response.status_code, 404)


class VisibilityRulesTests(APITestCase):
    """Who may be shown: verified + active + the right type."""

    def setUp(self):
        self.h = create_demo_hospitals()

    def search(self):
        return self.client.post(URL, {**DOWNTOWN, "radius_km": 5}, format="json").json()["count"]

    @override_settings(SHOW_UNVERIFIED_FACILITIES=False)
    def test_unverified_hidden_by_default(self):
        Facility.objects.filter(pk=self.h["D"].pk).update(is_verified=False)
        self.assertEqual(self.search(), 3)
        self.assertIsNone(get_hospital_by_id(self.h["D"].id))

    @override_settings(SHOW_UNVERIFIED_FACILITIES=True)
    def test_unverified_shown_when_dev_flag_on(self):
        Facility.objects.filter(pk=self.h["D"].pk).update(is_verified=False)
        self.assertEqual(self.search(), 4)

    def test_inactive_never_shown(self):
        Facility.objects.filter(pk=self.h["D"].pk).update(is_active=False)
        self.assertEqual(self.search(), 3)

    @override_settings(SHOW_UNVERIFIED_FACILITIES=True)
    def test_other_facility_types_not_returned_by_hospital_endpoint(self):
        Facility.objects.create(name="Police A", facility_type="police", latitude=30.0445, longitude=31.2358, is_verified=True)
        self.assertEqual(self.search(), 4)
        self.assertEqual(len(get_facilities_near(30.0444, 31.2357, 5, facility_type="police")), 1)
        self.assertEqual(len(get_facilities_near(30.0444, 31.2357, 5)), 5)    # no type filter = everything

    def test_bounding_box_never_loses_a_facility_inside_the_radius(self):
        # Compare the box+Haversine result with a brute-force Haversine over every row, at several radii
        everything = list(Facility.objects.all())
        for radius in (0.5, 2, 5, 10, 25):
            expected = {f.id for f in everything
                        if calculate_distance(30.0444, 31.2357, f.latitude, f.longitude) <= radius}
            found = {h["id"] for h in get_facilities_near(30.0444, 31.2357, radius)
                     if calculate_distance(30.0444, 31.2357, h["latitude"], h["longitude"]) <= radius}
            self.assertEqual(found, expected, f"radius {radius} km")


class ConstraintTests(APITestCase):
    def test_database_rejects_impossible_coordinates(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Facility.objects.create(name="Nowhere", facility_type="hospital", latitude=95, longitude=31)

    def test_place_id_is_unique_but_may_be_empty_many_times(self):
        Facility.objects.create(name="A", facility_type="hospital", latitude=30, longitude=31, place_id="X1")
        Facility.objects.create(name="B", facility_type="hospital", latitude=30, longitude=31)   # no place_id
        Facility.objects.create(name="C", facility_type="hospital", latitude=30, longitude=31)   # no place_id
        with self.assertRaises(IntegrityError), transaction.atomic():
            Facility.objects.create(name="D", facility_type="hospital", latitude=30, longitude=31, place_id="X1")


NEW_FORMAT_CSV = [
    {"facility_id": "H-1", "facility_type": "hospital", "facility_subtype": "hospital", "facility_name": "مستشفى أسيوط الجامعي",
     "governorate": "Assiut", "district_clean": "أسيوط", "latitude": "27.1809", "longitude": "31.1837",
     "address_clean": "شارع الجامعة", "phone_e164": "+20882333333", "specialty_tags": "cardiac;emergency",
     "location_verification": "cross_verified", "place_id": "PLACE_1", "business_status": "OPERATIONAL"},
    {"facility_id": "P-1", "facility_type": "police", "facility_name": "قسم شرطة أول أسيوط",
     "governorate": "Assiut", "latitude": "27.18", "longitude": "31.18", "location_verification": "needs_review", "place_id": "PLACE_2"},
    {"facility_id": "F-1", "facility_type": "fire_station", "facility_name": "مطافئ أسيوط",
     "governorate": "Assiut", "latitude": "27.19", "longitude": "31.19", "location_verification": "cross_verified", "place_id": "PLACE_3",
     "business_status": "CLOSED_TEMPORARILY"},
    # rows that must be skipped
    {"facility_id": "X-1", "facility_type": "hospital", "facility_name": "Far away", "latitude": "48.85", "longitude": "2.35"},
    {"facility_id": "X-2", "facility_type": "hospital", "facility_name": "", "latitude": "27.1", "longitude": "31.1"},
    {"facility_id": "X-3", "facility_type": "airport", "facility_name": "Not an emergency facility", "latitude": "27.1", "longitude": "31.1"},
    {"facility_id": "X-4", "facility_type": "hospital", "facility_name": "Bad coords", "latitude": "abc", "longitude": "31.1"},
]


class ImportCommandTests(APITestCase):
    def write_csv(self, rows, name="facilities.csv"):
        path = Path(tempfile.mkdtemp()) / name
        cols = sorted({k for r in rows for k in r})
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        return str(path)

    def run_import(self, path, *args):
        out = StringIO()
        call_command("import_facilities", path, *args, stdout=out)
        return out.getvalue()

    def test_row_mapping(self):
        fields, err = row_to_fields(NEW_FORMAT_CSV[0])
        self.assertIsNone(err)
        self.assertEqual(fields["name"], "مستشفى أسيوط الجامعي")
        self.assertEqual(fields["phone"], "+20882333333")
        self.assertEqual(fields["specialty_tags"], ["cardiac", "emergency"])
        self.assertTrue(fields["is_verified"])

    def test_import_creates_skips_and_flags_correctly(self):
        out = self.run_import(self.write_csv(NEW_FORMAT_CSV))
        self.assertEqual(Facility.objects.count(), 3)
        self.assertIn("4 skipped", out)
        self.assertEqual(Facility.objects.get(place_id="PLACE_1").is_verified, True)
        self.assertEqual(Facility.objects.get(place_id="PLACE_2").is_verified, False)          # needs_review
        self.assertEqual(Facility.objects.get(place_id="PLACE_3").is_active, False)            # temporarily closed
        self.assertEqual(Facility.objects.get(place_id="PLACE_1").source, "google_places")

    def test_import_is_repeatable_and_updates_in_place(self):
        path = self.write_csv(NEW_FORMAT_CSV)
        self.run_import(path)
        edited = [dict(r) for r in NEW_FORMAT_CSV]
        edited[0]["phone_e164"] = "+20889999999"
        self.run_import(self.write_csv(edited))
        self.assertEqual(Facility.objects.count(), 3)                                          # nothing duplicated
        self.assertEqual(Facility.objects.get(place_id="PLACE_1").phone, "+20889999999")

    def test_dry_run_changes_nothing(self):
        out = self.run_import(self.write_csv(NEW_FORMAT_CSV), "--dry-run")
        self.assertEqual(Facility.objects.count(), 0)
        self.assertIn("[dry run]", out)

    def test_source_option(self):
        self.run_import(self.write_csv(NEW_FORMAT_CSV), "--source", "osm")
        self.assertEqual(Facility.objects.filter(source="osm").count(), 3)

    def test_old_hospital_csv_format_is_accepted(self):
        old = [{"hospital_id": "NEW0001", "hospital_name": "مستشفى قديم", "governorate": "Sohag",
                "latitude": "26.55", "longitude": "31.69", "phone_primary": "093 1234567", "location_verification": "needs_review"}]
        self.run_import(self.write_csv(old))
        f = Facility.objects.get()
        self.assertEqual((f.name, f.facility_type, f.phone, f.facility_code), ("مستشفى قديم", "hospital", "093 1234567", "NEW0001"))

    def test_csv_without_required_columns_is_rejected_with_a_clear_message(self):
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            self.run_import(self.write_csv([{"foo": "1"}]))


class AdminSmokeTests(APITestCase):
    """Every model registered in the Django admin must open without errors (list + add + change pages)."""

    def test_all_admin_pages_open(self):
        from django.apps import apps
        from django.contrib import admin
        from django.contrib.auth import get_user_model
        from django.urls import reverse

        create_demo_hospitals()
        admin_user = get_user_model().objects.create_superuser("root", password="x-Pass-12345")
        self.client.force_login(admin_user)
        checked = 0
        for model in admin.site._registry:
            label = f"{model._meta.app_label}_{model._meta.model_name}"
            self.assertEqual(self.client.get(reverse(f"admin:{label}_changelist")).status_code, 200, label)
            # the status history is an append-only audit trail: nobody may add rows by hand
            expected_add = 403 if model._meta.model_name == "statusevent" else 200
            self.assertEqual(self.client.get(reverse(f"admin:{label}_add")).status_code, expected_add, label)
            checked += 1
        first = Facility.objects.first()
        self.assertEqual(self.client.get(reverse("admin:hospitals_facility_change", args=[first.pk])).status_code, 200)
        self.assertGreaterEqual(checked, 8)
