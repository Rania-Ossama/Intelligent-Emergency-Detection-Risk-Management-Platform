"""
Create demo STAFF accounts and one demo (anonymous) emergency, so the team can try the platform end to end.

    python manage.py seed_demo_data
    python manage.py seed_demo_data --password "SomethingBetter123"

Safe to run repeatedly. DEMO ONLY - never run this against a real/production database.
People asking for help have no accounts, so there is no demo "consumer": the demo request is anonymous.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from emergencies.models import EmergencyRequest
from emergencies.services import assign_facility, change_request_status, create_request, record_location
from hospitals.models import Facility, FacilityStatus, ProviderStaff, Unit

User = get_user_model()
DEMO_MESSAGE = "Demo: chest pain, need an ambulance"


class Command(BaseCommand):
    help = "Create demo provider / admin accounts and one sample anonymous emergency request."

    def add_arguments(self, parser):
        parser.add_argument("--password", default="ChangeMe-12345")

    def handle(self, *args, **opts):
        facility = Facility.objects.filter(facility_type="hospital", is_active=True).first()
        if facility is None:
            raise CommandError("No facilities yet. Run import_facilities first (or add one in /admin/).")

        pw = opts["password"]
        provider, _ = User.objects.get_or_create(
            username="demo_provider", defaults={"role": "provider_staff", "phone": "+201000000002", "email": "provider@example.com"})
        admin, _ = User.objects.get_or_create(
            username="demo_admin", defaults={"is_staff": True, "is_superuser": True, "email": "admin@example.com"})
        for u in (provider, admin):
            u.set_password(pw)
            u.save()

        ProviderStaff.objects.get_or_create(user=provider, facility=facility, defaults={"is_approved": True, "staff_role": "dispatcher"})
        FacilityStatus.objects.get_or_create(facility=facility, defaults={"open_24h": True, "beds_available": 5, "has_icu": True})
        Unit.objects.get_or_create(facility=facility, callsign="AMB-1", defaults={"unit_type": "ambulance", "status": "available"})

        req = EmergencyRequest.objects.filter(message_text=DEMO_MESSAGE).first()
        if req is None:
            req = create_request(
                facility.latitude + 0.01, facility.longitude + 0.01, message_text=DEMO_MESSAGE,
                input_method="text", suggested_category="medical", confirmed_category="medical", accuracy_m=12,
            )
            assign_facility(req, facility, dispatched_by=provider, eta_minutes=9.5, distance_km=3.2)
            change_request_status(req, "accepted", actor=provider, note="Demo")
            record_location(req, facility.latitude + 0.009, facility.longitude + 0.009, accuracy_m=10)   # the person moved a bit

        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready (linked to '{facility.name}'). Staff logins: demo_provider / demo_admin, password: {pw}\n"
            f"Demo request handle (public_id): {req.public_id}"))
