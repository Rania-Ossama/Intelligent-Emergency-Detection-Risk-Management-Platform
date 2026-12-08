
import uuid

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


# ==========================================================
# Validation
# ==========================================================

ALLOWED_REQUIRED_SERVICES = {
    "ambulance",
    "police",
    "fire_rescue",
}


def validate_required_services(value):
    """Validate the list of services returned by classification."""

    if not isinstance(value, list):
        raise ValidationError("Required services must be a list.")

    if any(not isinstance(item, str) for item in value):
        raise ValidationError("Every required service must be text.")

    unknown_services = set(value) - ALLOWED_REQUIRED_SERVICES

    if unknown_services:
        raise ValidationError(
            f"Unknown emergency services: {unknown_services}"
        )

    if len(value) != len(set(value)):
        raise ValidationError("Duplicate services are not allowed.")


# ==========================================================
# Abstract base model
# ==========================================================

class TimeStampedModel(models.Model):
    """Reusable timestamps for database entities."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# ==========================================================
# Emergency Report
# ==========================================================

class EmergencyReport(TimeStampedModel):

    class InputMethod(models.TextChoices):
        TEXT = "text", "Text"
        VOICE = "voice", "Voice"

    class LocationSource(models.TextChoices):
        GPS = "gps", "GPS"
        ADDRESS = "address", "Manual Address"
        MAP = "map", "Map Selection"
        UNKNOWN = "unknown", "Unknown"

    class IncidentType(models.TextChoices):
        FIRE = "fire", "Fire"
        ROAD_ACCIDENT = "road_accident", "Road Accident"
        BOTH = "both", "Fire and Road Accident"
        UNKNOWN = "unknown", "Unknown"

    class Severity(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"
        UNKNOWN = "unknown", "Unknown"

    class ProcessingStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        NEEDS_REVIEW = "needs_review", "Needs Review"
        FAILED = "failed", "Failed"

    class CaseStatus(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        ANALYSIS_COMPLETED = "analysis_completed", "Analysis Completed"
        RECOMMENDATIONS_READY = (
            "recommendations_ready",
            "Recommendations Ready"
        )
        CONTACT_ACTION_INITIATED = (
            "contact_action_initiated",
            "Contact Action Initiated"
        )
        CLOSED = "closed", "Closed"

    # Unique public case reference
    public_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True
    )

    # Citizen input
    input_method = models.CharField(
        max_length=10,
        choices=InputMethod.choices,
        default=InputMethod.TEXT
    )

    description = models.TextField(blank=True)

    # Original speech-to-text transcription
    transcript = models.TextField(blank=True)

    # Uploaded voice recording
    audio_file = models.FileField(
        upload_to="emergency_audio/%Y/%m/",
        null=True,
        blank=True
    )

    # Incident location
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(-90),
            MaxValueValidator(90)
        ]
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(-180),
            MaxValueValidator(180)
        ]
    )

    address = models.CharField(max_length=500, blank=True)

    location_source = models.CharField(
        max_length=10,
        choices=LocationSource.choices,
        default=LocationSource.UNKNOWN
    )

    # AI classification
    incident_type = models.CharField(
        max_length=20,
        choices=IncidentType.choices,
        default=IncidentType.UNKNOWN
    )

    severity = models.CharField(
        max_length=10,
        choices=Severity.choices,
        default=Severity.UNKNOWN
    )

    classification_confidence = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(1)
        ]
    )

    required_services = models.JSONField(
        default=list,
        blank=True,
        validators=[validate_required_services]
    )

    extracted_information = models.JSONField(
        default=dict,
        blank=True
    )

    # AI processing lifecycle
    processing_status = models.CharField(
        max_length=20,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.PENDING
    )

    # Citizen-facing case lifecycle
    case_status = models.CharField(
        max_length=30,
        choices=CaseStatus.choices,
        default=CaseStatus.SUBMITTED
    )

    # Model metadata for traceability
    classification_model = models.CharField(
        max_length=100,
        blank=True
    )

    classification_version = models.CharField(
        max_length=50,
        blank=True
    )

    # ======================================================
    # Model validation
    # ======================================================

    def clean(self):
        super().clean()

        errors = {}

        if self.input_method == self.InputMethod.TEXT:
            if not self.description.strip():
                errors["description"] = (
                    "A text description is required for text reports."
                )

        if self.input_method == self.InputMethod.VOICE:
            has_audio = bool(self.audio_file)
            has_text = bool(self.transcript.strip() or self.description.strip())

            if not has_audio and not has_text:
                errors["audio_file"] = (
                    "A voice report must contain audio or transcription."
                )

        # Latitude and longitude must be provided together
        if (self.latitude is None) != (self.longitude is None):
            errors["latitude"] = (
                "Latitude and longitude must be provided together."
            )
            errors["longitude"] = (
                "Latitude and longitude must be provided together."
            )

        if errors:
            raise ValidationError(errors)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Emergency Report"
        verbose_name_plural = "Emergency Reports"

    def __str__(self):
        return (
            f"Emergency {self.public_id} "
            f"- {self.incident_type}"
        )


# ==========================================================
# Emergency Status History
# ==========================================================

class EmergencyStatusEvent(models.Model):

    class ActorType(models.TextChoices):
        SYSTEM = "system", "System"
        CITIZEN = "citizen", "Citizen"
        OPERATOR = "operator", "Operator"

    report = models.ForeignKey(
        EmergencyReport,
        on_delete=models.CASCADE,
        related_name="status_history"
    )

    status = models.CharField(
        max_length=30,
        choices=EmergencyReport.CaseStatus.choices
    )

    message = models.CharField(max_length=300, blank=True)

    actor_type = models.CharField(
        max_length=10,
        choices=ActorType.choices,
        default=ActorType.SYSTEM
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "Emergency Status Event"
        verbose_name_plural = "Emergency Status Events"

    def __str__(self):
        return f"{self.report.public_id} - {self.status}"
