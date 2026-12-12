import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class EmergencyRequest(models.Model):
    """
    "I need help" - created from the frontend Request page.

    PRIVACY BY DESIGN: the person asking for help has no account and enters no personal data.
    We only receive LIVE data: what they say (typed, or the transcript of a voice message) and where they are.
    Nothing here identifies the person: no name, phone, e-mail, account or IP address.

    `public_id` is a random, unguessable handle. The person's phone keeps it so it can check the
    status of the request or cancel it - it replaces a login. Treat it as a secret (never list it publicly).

    The frontend flow is: person describes the emergency -> system SUGGESTS a category -> person CONFIRMS.
    Both values are kept so you can later measure how often the suggestion was right.
    """

    class Category(models.TextChoices):
        MEDICAL = "medical", "Medical"
        FIRE = "fire", "Fire"
        ROAD_ACCIDENT = "road_accident", "Road accident"

    class InputMethod(models.TextChoices):
        TEXT = "text", "Typed"
        VOICE = "voice", "Voice (transcribed to text)"

    class Status(models.TextChoices):
        PENDING = "pending", "Waiting for a responder"
        ACCEPTED = "accepted", "Accepted"
        EN_ROUTE = "en_route", "Help is on the way"
        ARRIVED = "arrived", "Help arrived"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled by the person"
        REJECTED = "rejected", "Rejected"
        EXPIRED = "expired", "Expired (nobody answered)"
        FALSE_ALARM = "false_alarm", "Marked as a false alarm"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    # --- what the person sent (live data) ---------------------------------------
    input_method = models.CharField(
        max_length=5, choices=InputMethod.choices, default=InputMethod.TEXT
    )
    # Typed text, or the transcript of the voice message. The audio itself is NOT stored.
    # May be empty: someone who cannot type or speak can still send just their location.
    message_text = models.TextField(blank=True)
    suggested_category = models.CharField(max_length=20, choices=Category.choices, blank=True)
    confirmed_category = models.CharField(max_length=20, choices=Category.choices, blank=True)

    # --- where the person is: the LATEST position (history is in LocationUpdate) ----
    latitude = models.FloatField()
    longitude = models.FloatField()
    location_accuracy_m = models.FloatField(null=True, blank=True)
    location_updated_at = models.DateTimeField(default=timezone.now)

    status = models.CharField(
        max_length=11, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Set by `manage.py scrub_old_requests` once the personal content has been erased.
    scrubbed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "created_at"], name="req_status_created_idx")]
        constraints = [
            models.CheckConstraint(
                condition=Q(latitude__gte=-90, latitude__lte=90),
                name="req_latitude_range",
            ),
            models.CheckConstraint(
                condition=Q(longitude__gte=-180, longitude__lte=180),
                name="req_longitude_range",
            ),
        ]

    def __str__(self):
        return f"Request #{self.pk} ({self.confirmed_category or self.suggested_category or '?'}, {self.status})"


class LocationUpdate(models.Model):
    """
    One position report. The person's phone keeps sending these while the request is open, so
    responders see where the person is NOW (and can see the path later). Erased by scrub_old_requests.
    """

    request = models.ForeignKey(EmergencyRequest, on_delete=models.CASCADE, related_name="locations")
    latitude = models.FloatField()
    longitude = models.FloatField()
    accuracy_m = models.FloatField(null=True, blank=True)
    recorded_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["recorded_at", "id"]
        indexes = [models.Index(fields=["request", "recorded_at"], name="loc_request_time_idx")]
        constraints = [
            models.CheckConstraint(
                condition=Q(latitude__gte=-90, latitude__lte=90),
                name="loc_latitude_range",
            ),
            models.CheckConstraint(
                condition=Q(longitude__gte=-180, longitude__lte=180),
                name="loc_longitude_range",
            ),
        ]

    def __str__(self):
        return f"Request {self.request_id} @ {self.latitude:.5f},{self.longitude:.5f}"


class Dispatch(models.Model):
    """
    One facility (and optionally one vehicle) assigned to answer a request.
    Separate from the request because one request can need several responders
    (a road accident may need an ambulance AND the police).
    """

    class Status(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        ACCEPTED = "accepted", "Accepted"
        EN_ROUTE = "en_route", "En route"
        ARRIVED = "arrived", "Arrived"
        COMPLETED = "completed", "Completed"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    request = models.ForeignKey(EmergencyRequest, on_delete=models.CASCADE, related_name="dispatches")
    facility = models.ForeignKey(
        "hospitals.Facility", on_delete=models.PROTECT, related_name="dispatches"
    )
    unit = models.ForeignKey(
        "hospitals.Unit", null=True, blank=True, on_delete=models.SET_NULL, related_name="dispatches"
    )
    dispatched_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ASSIGNED, db_index=True)

    eta_minutes = models.FloatField(null=True, blank=True)   # from the routing service when assigned
    distance_km = models.FloatField(null=True, blank=True)

    assigned_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    arrived_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "dispatches"
        constraints = [
            models.UniqueConstraint(fields=["request", "facility"], name="one_dispatch_per_facility_per_request"),
        ]

    def __str__(self):
        return f"Dispatch #{self.pk}: request {self.request_id} -> {self.facility.name}"


class StatusEvent(models.Model):
    """Append-only history of every status change. Gives the audit trail and response-time statistics."""

    request = models.ForeignKey(EmergencyRequest, on_delete=models.CASCADE, related_name="events")
    dispatch = models.ForeignKey(Dispatch, null=True, blank=True, on_delete=models.SET_NULL, related_name="events")
    from_status = models.CharField(max_length=11, blank=True)
    to_status = models.CharField(max_length=11)
    # empty when the change was made by the person asking for help (they have no account)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"Request {self.request_id}: {self.from_status or '-'} -> {self.to_status}"
