from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Profile storing role metadata for requesters and emergency providers."""

    class Role(models.TextChoices):
        EMERGENCY_REQUESTER = "emergency_requester", "Emergency Requester"
        EMERGENCY_PROVIDER = "emergency_provider", "Emergency Response Provider"

    class ProviderType(models.TextChoices):
        NONE = "none", "Not Applicable"
        AMBULANCE = "ambulance", "Ambulance Service"
        HOSPITAL = "hospital", "Hospital"
        FIRE_DEPARTMENT = "fire_department", "Fire Department"
        POLICE = "police", "Police"
        OTHER = "other", "Other Provider"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(
        max_length=30,
        choices=Role.choices,
        default=Role.EMERGENCY_REQUESTER,
    )
    provider_type = models.CharField(
        max_length=30,
        choices=ProviderType.choices,
        default=ProviderType.NONE,
    )
    organization_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"
