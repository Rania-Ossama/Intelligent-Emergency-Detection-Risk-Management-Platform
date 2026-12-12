import uuid
from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.utils import timezone

from hospitals.models import Facility
from .models import Dispatch, EmergencyRequest, LocationUpdate, StatusEvent
from .services import (
    InvalidTransition, RequestClosed, assign_facility, cancel_by_requester, change_dispatch_status,
    change_request_status, create_request, mark_false_alarm, record_location,
)

User = get_user_model()


def new_request(**kw):
    defaults = dict(message_text="chest pain", confirmed_category="medical")
    defaults.update(kw)
    return create_request(kw.pop("latitude", 30.04), kw.pop("longitude", 31.23), **{
        k: v for k, v in defaults.items() if k not in ("latitude", "longitude")})


class PrivacyByDesignTests(TestCase):
    def test_a_request_holds_no_personal_identifiers(self):
        """Regression guard: if someone adds one of these columns later, this test fails and forces a discussion."""
        fields = {f.name for f in EmergencyRequest._meta.get_fields()}
        for forbidden in ("consumer", "user", "name", "full_name", "phone", "guest_phone", "email", "ip", "ip_address", "device_id"):
            self.assertNotIn(forbidden, fields)
        loc_fields = {f.name for f in LocationUpdate._meta.get_fields()}
        self.assertFalse(loc_fields & {"user", "phone", "email", "ip_address"})

    def test_the_handle_is_a_random_uuid_and_unique(self):
        a, b = new_request(), new_request()
        self.assertIsInstance(a.public_id, uuid.UUID)
        self.assertNotEqual(a.public_id, b.public_id)
        self.assertEqual(a.public_id.version, 4)


class CreateRequestTests(TestCase):
    def test_only_live_data_is_needed(self):
        r = create_request(30.04, 31.23)                      # no message, no category: just a location (e.g. cannot type or speak)
        self.assertEqual((r.status, r.message_text, r.input_method), ("pending", "", "text"))
        self.assertEqual(r.locations.count(), 1)
        self.assertEqual(StatusEvent.objects.filter(request=r).count(), 1)

    def test_text_and_voice_are_both_stored_as_text(self):
        t = create_request(30.04, 31.23, message_text="حريق في العمارة", input_method="text")
        v = create_request(30.04, 31.23, message_text="there was an accident", input_method="voice", suggested_category="road_accident")
        self.assertEqual(t.message_text, "حريق في العمارة")           # Arabic survives intact
        self.assertEqual((v.input_method, v.suggested_category, v.confirmed_category), ("voice", "road_accident", ""))

    def test_impossible_coordinates_are_rejected_by_the_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_request(120, 31.23)


class LiveLocationTests(TestCase):
    def test_updates_are_kept_as_history_and_the_latest_is_on_the_request(self):
        r = create_request(30.0400, 31.2300, accuracy_m=20)
        record_location(r, 30.0410, 31.2310, accuracy_m=8)
        record_location(r, 30.0420, 31.2320)
        r.refresh_from_db()
        self.assertEqual((r.latitude, r.longitude), (30.0420, 31.2320))
        self.assertEqual(r.locations.count(), 3)
        self.assertEqual(list(r.locations.values_list("latitude", flat=True)), [30.0400, 30.0410, 30.0420])   # in time order

    def test_a_finished_request_no_longer_accepts_locations(self):
        r = create_request(30.04, 31.23)
        cancel_by_requester(r)
        with self.assertRaises(RequestClosed):
            record_location(r, 30.05, 31.24)
        self.assertEqual(r.locations.count(), 1)


class StatusRulesTests(TestCase):
    def setUp(self):
        self.req = new_request()
        self.staff = User.objects.create_user("staff", password="x")

    def test_normal_lifecycle_is_logged_step_by_step(self):
        for step in ("accepted", "en_route", "arrived", "completed"):
            change_request_status(self.req, step, actor=self.staff)
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "completed")
        self.assertEqual(
            list(StatusEvent.objects.filter(request=self.req).values_list("from_status", "to_status")),
            [("", "pending"), ("pending", "accepted"), ("accepted", "en_route"), ("en_route", "arrived"), ("arrived", "completed")],
        )

    def test_illegal_jump_is_refused_and_nothing_is_written(self):
        before = StatusEvent.objects.count()
        with self.assertRaises(InvalidTransition):
            change_request_status(self.req, "completed")
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "pending")
        self.assertEqual(StatusEvent.objects.count(), before)

    def test_finished_requests_cannot_be_reopened(self):
        cancel_by_requester(self.req)
        with self.assertRaises(InvalidTransition):
            change_request_status(self.req, "accepted")

    def test_the_person_cancelling_has_no_actor_but_a_responder_does(self):
        cancel_by_requester(self.req)
        self.assertIsNone(StatusEvent.objects.filter(request=self.req, to_status="cancelled").get().actor)
        other = new_request()
        mark_false_alarm(other, self.staff)
        e = StatusEvent.objects.filter(request=other, to_status="false_alarm").get()
        self.assertEqual(e.actor, self.staff)

    def test_false_alarm_is_possible_from_every_open_state_and_final(self):
        for path in ([], ["accepted"], ["accepted", "en_route"], ["accepted", "en_route", "arrived"]):
            r = new_request()
            for s in path:
                change_request_status(r, s)
            mark_false_alarm(r, self.staff)
            with self.assertRaises(InvalidTransition):
                change_request_status(r, "accepted")


class DispatchTests(TestCase):
    def setUp(self):
        self.req = new_request(confirmed_category="road_accident")
        self.ambulance = Facility.objects.create(name="Ambulance 1", facility_type="ambulance", latitude=30.05, longitude=31.24)
        self.police = Facility.objects.create(name="Police 1", facility_type="police", latitude=30.04, longitude=31.22)

    def test_one_request_can_have_several_responders(self):
        assign_facility(self.req, self.ambulance, eta_minutes=7)
        assign_facility(self.req, self.police, eta_minutes=11)
        self.assertEqual(self.req.dispatches.count(), 2)

    def test_same_facility_cannot_be_assigned_twice_to_one_request(self):
        assign_facility(self.req, self.ambulance)
        with self.assertRaises(IntegrityError), transaction.atomic():
            assign_facility(self.req, self.ambulance)

    def test_dispatch_timestamps_are_filled_as_it_progresses(self):
        d = assign_facility(self.req, self.ambulance)
        self.assertIsNone(d.accepted_at)
        for step in ("accepted", "en_route", "arrived", "completed"):
            d = change_dispatch_status(d, step)
        self.assertLess(d.accepted_at, d.completed_at)
        self.assertIsNotNone(d.arrived_at)

    def test_illegal_dispatch_jump_is_refused(self):
        d = assign_facility(self.req, self.ambulance)
        with self.assertRaises(InvalidTransition):
            change_dispatch_status(d, "arrived")

    def test_a_facility_with_dispatch_history_cannot_be_deleted(self):
        assign_facility(self.req, self.ambulance)
        with self.assertRaises(ProtectedError):
            self.ambulance.delete()                    # deactivate (is_active=False) instead


class ScrubCommandTests(TestCase):
    def make_old(self, status, days_ago, **kw):
        r = new_request(**kw)
        LocationUpdate.objects.create(request=r, latitude=30.0411, longitude=31.2322)
        EmergencyRequest.objects.filter(pk=r.pk).update(
            status=status, updated_at=timezone.now() - timedelta(days=days_ago))
        return EmergencyRequest.objects.get(pk=r.pk)

    def run_scrub(self, *args):
        out = StringIO()
        call_command("scrub_old_requests", *args, stdout=out)
        return out.getvalue()

    def test_old_finished_request_loses_personal_content_but_keeps_statistics(self):
        r = self.make_old("completed", 40, message_text="my building is on fire", latitude=30.04567, longitude=31.23456)
        change_request_events_before = StatusEvent.objects.filter(request=r).count()
        self.run_scrub("--days", "30")
        r.refresh_from_db()
        self.assertEqual(r.message_text, "")
        self.assertEqual((r.latitude, r.longitude), (30.05, 31.23))          # ~1 km precision only
        self.assertIsNotNone(r.scrubbed_at)
        self.assertEqual(r.locations.count(), 0)
        self.assertEqual(r.status, "completed")                               # still countable in statistics
        self.assertEqual(r.confirmed_category, "medical")
        self.assertEqual(StatusEvent.objects.filter(request=r).count(), change_request_events_before)

    def test_recent_and_still_open_requests_are_never_touched(self):
        recent = self.make_old("completed", 5)
        still_open = self.make_old("pending", 400)                            # old but not finished: must survive
        self.run_scrub("--days", "30")
        for r in (recent, still_open):
            r.refresh_from_db()
            self.assertEqual(r.message_text, "chest pain")
            self.assertIsNone(r.scrubbed_at)
            self.assertEqual(r.locations.count(), 2)

    def test_dry_run_changes_nothing_and_a_second_run_is_a_no_op(self):
        r = self.make_old("cancelled", 60)
        self.assertIn("1 finished", self.run_scrub("--days", "30", "--dry-run"))
        r.refresh_from_db()
        self.assertEqual(r.message_text, "chest pain")
        self.run_scrub("--days", "30")
        self.assertIn("0 finished", self.run_scrub("--days", "30"))


class SeedCommandTests(TestCase):
    def test_seed_needs_facilities_then_is_repeatable(self):
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            call_command("seed_demo_data", stdout=StringIO())
        Facility.objects.create(name="H", facility_type="hospital", latitude=30, longitude=31)
        call_command("seed_demo_data", stdout=StringIO())
        call_command("seed_demo_data", stdout=StringIO())          # second run must not duplicate anything
        self.assertEqual(User.objects.count(), 2)                  # staff only: nobody else has an account
        self.assertEqual(EmergencyRequest.objects.count(), 1)
        self.assertEqual(Dispatch.objects.count(), 1)
        self.assertEqual(LocationUpdate.objects.count(), 2)
