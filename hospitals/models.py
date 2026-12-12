from django.conf import settings
from django.db import models
from django.db.models import Q


class Facility(models.Model):
    """
    A place that can help in an emergency: hospital, police station, fire station or
    ambulance station. Each row is also a "service provider" organisation: staff accounts
    are linked to it through ProviderStaff, and requests are dispatched to it.

    The API contract used by services/views is: id, name, address, latitude, longitude, phone.
    """

    class FacilityType(models.TextChoices):
        HOSPITAL = "hospital", "Hospital"
        POLICE = "police", "Police station"
        FIRE_STATION = "fire_station", "Fire station"
        AMBULANCE = "ambulance", "Ambulance station"

    class Source(models.TextChoices):
        GOOGLE_PLACES = "google_places", "Google Places API"
        OSM = "osm", "OpenStreetMap"
        OFFICIAL = "official", "Official source (ministry, GAHAR, ...)"
        MANUAL = "manual", "Entered / verified by the team"

    # --- identity / provenance ------------------------------------------------
    facility_code = models.CharField(
        max_length=40, unique=True, null=True, blank=True,
        help_text="Id used in our data files, e.g. H-3fa9c1d2.",
    )
    place_id = models.CharField(
        max_length=255, unique=True, null=True, blank=True,
        help_text="Google place_id (the only Google value that may be stored long-term).",
    )
    osm_ref = models.CharField(max_length=40, blank=True, help_text="e.g. node/123456")
    source = models.CharField(
        max_length=20, choices=Source.choices, default=Source.MANUAL, db_index=True
    )
    source_retrieved_at = models.DateTimeField(
        null=True, blank=True,
        help_text="When the data was downloaded. Matters for Google-sourced data (see docs).",
    )

    # --- what it is -----------------------------------------------------------
    facility_type = models.CharField(max_length=20, choices=FacilityType.choices)
    facility_subtype = models.CharField(max_length=50, blank=True)
    name = models.CharField(max_length=255)
    alternate_names = models.CharField(max_length=255, blank=True)

    # --- where it is ----------------------------------------------------------
    governorate = models.CharField(max_length=50, blank=True, db_index=True)
    district = models.CharField(max_length=100, blank=True)
    address = models.TextField(blank=True)
    latitude = models.FloatField()
    longitude = models.FloatField()

    # --- how to reach it ------------------------------------------------------
    phone = models.CharField(max_length=32, blank=True, help_text="Main number, E.164 (+20...).")
    phone_all = models.CharField(max_length=255, blank=True)
    google_maps_uri = models.URLField(max_length=500, blank=True)

    # --- classification used by the app ----------------------------------------
    facility_category = models.CharField(max_length=40, blank=True)
    operator_type = models.CharField(max_length=20, blank=True)  # public / private / unknown
    specialty_tags = models.JSONField(default=list, blank=True)  # ["cardiac", "pediatric", ...]
    maternal_relevance = models.CharField(max_length=20, blank=True)  # likely/possible/unlikely/...

    # --- data quality ---------------------------------------------------------
    location_verification = models.CharField(max_length=20, blank=True)  # cross_verified / needs_review
    confidence_level = models.CharField(max_length=10, blank=True)
    quality_flags = models.TextField(blank=True)
    is_verified = models.BooleanField(
        default=False, db_index=True,
        help_text="Only verified facilities are served by the API (see SHOW_UNVERIFIED_FACILITIES).",
    )
    is_active = models.BooleanField(
        default=True, help_text="Untick for closed/removed facilities instead of deleting them."
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "facilities"
        ordering = ["name"]
        indexes = [
            # the "find nearby" query filters on exactly these columns
            models.Index(
                fields=["facility_type", "is_active", "latitude", "longitude"],
                name="fac_nearby_idx",
            ),
            models.Index(fields=["governorate", "facility_type"], name="fac_gov_type_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(latitude__gte=-90, latitude__lte=90),
                name="fac_latitude_range",
            ),
            models.CheckConstraint(
                condition=Q(longitude__gte=-180, longitude__lte=180),
                name="fac_longitude_range",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.facility_type})"


class FacilityStatus(models.Model):
    """
    Live-ish information reported by the facility's own staff (no public bed API exists).
    One row per facility, replaced in place; `updated_at` tells how fresh it is.
    """

    facility = models.OneToOneField(
        Facility, on_delete=models.CASCADE, related_name="status"
    )
    open_24h = models.BooleanField(default=False)
    beds_available = models.PositiveIntegerField(null=True, blank=True)
    has_icu = models.BooleanField(default=False)
    has_nicu = models.BooleanField(default=False)
    has_blood_bank = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )

    class Meta:
        verbose_name_plural = "facility statuses"

    def __str__(self):
        return f"Status of {self.facility}"


class Unit(models.Model):
    """A vehicle that a facility can send: ambulance, fire truck, police car."""

    class UnitType(models.TextChoices):
        AMBULANCE = "ambulance", "Ambulance"
        FIRE_TRUCK = "fire_truck", "Fire truck"
        POLICE_CAR = "police_car", "Police car"

    class UnitStatus(models.TextChoices):
        AVAILABLE = "available", "Available"
        BUSY = "busy", "Busy"
        OFFLINE = "offline", "Offline"

    facility = models.ForeignKey(Facility, on_delete=models.CASCADE, related_name="units")
    unit_type = models.CharField(max_length=20, choices=UnitType.choices)
    callsign = models.CharField(max_length=50)
    status = models.CharField(
        max_length=10, choices=UnitStatus.choices, default=UnitStatus.OFFLINE, db_index=True
    )
    last_latitude = models.FloatField(null=True, blank=True)
    last_longitude = models.FloatField(null=True, blank=True)
    last_seen = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["facility", "callsign"], name="unit_callsign_per_facility"),
        ]

    def __str__(self):
        return f"{self.callsign} ({self.unit_type}) - {self.facility.name}"


class ProviderStaff(models.Model):
    """
    Links a login (User with role provider_staff) to the facility they work for.
    An admin must approve it (is_approved) before the person can see or answer requests.
    """

    class StaffRole(models.TextChoices):
        DISPATCHER = "dispatcher", "Dispatcher"
        MANAGER = "manager", "Manager"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="facility_memberships"
    )
    facility = models.ForeignKey(Facility, on_delete=models.CASCADE, related_name="staff")
    staff_role = models.CharField(
        max_length=12, choices=StaffRole.choices, default=StaffRole.DISPATCHER
    )
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "provider staff"
        constraints = [
            models.UniqueConstraint(fields=["user", "facility"], name="one_membership_per_facility"),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.user_id and self.user.role != "provider_staff":
            raise ValidationError({"user": "Only users with the role 'provider_staff' can be linked to a facility."})

    def __str__(self):
        return f"{self.user} @ {self.facility}"
