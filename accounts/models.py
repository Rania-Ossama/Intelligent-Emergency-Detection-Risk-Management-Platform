from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    regex=r"^\+?[0-9]{8,15}$",
    message="Enter a phone number with 8-15 digits, optionally starting with +.",
)


class User(AbstractUser):
    """
    Login accounts exist ONLY for people who work on the platform.

    People asking for help never register and are never stored here: they send live data
    (their message and location) and nothing else - see emergencies.EmergencyRequest.

      provider_staff  works for a facility (hospital, ambulance station, fire station, police)
                      and answers requests. Which facility? -> hospitals.ProviderStaff
      admin           runs the platform (verifies facilities, approves staff)
    """

    class Role(models.TextChoices):
        PROVIDER_STAFF = "provider_staff", "Provider staff (responds to requests)"
        ADMIN = "admin", "Platform admin"

    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.PROVIDER_STAFF, db_index=True
    )
    # Optional work phone of the staff member. Unique when present; stored as NULL (never "") when empty.
    phone = models.CharField(
        max_length=20, unique=True, null=True, blank=True, validators=[phone_validator]
    )

    def save(self, *args, **kwargs):
        if self.phone == "":
            self.phone = None
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_provider_staff(self):
        return self.role == self.Role.PROVIDER_STAFF

    def __str__(self):
        return f"{self.get_username()} ({self.role})"
