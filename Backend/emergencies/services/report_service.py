
from django.db import transaction

from emergencies.models import (
    EmergencyReport,
    EmergencyStatusEvent,
)


@transaction.atomic
def create_emergency_report(
    *,
    input_method,
    description="",
    transcript="",
    audio_file=None,
    latitude=None,
    longitude=None,
    address="",
    location_source=EmergencyReport.LocationSource.UNKNOWN,
):
    """
    Create an emergency report and its initial status event.

    This service handles the report creation use case.
    AI classification and resource allocation are handled
    by separate services.
    """

    report = EmergencyReport(
        input_method=input_method,
        description=description,
        transcript=transcript,
        audio_file=audio_file,
        latitude=latitude,
        longitude=longitude,
        address=address,
        location_source=location_source,
    )

    # Validate the report before saving it
    report.full_clean()

    # Save the emergency report
    report.save()

    # Record the initial case status
    EmergencyStatusEvent.objects.create(
        report=report,
        status=report.case_status,
        message="Emergency report received.",
        actor_type=EmergencyStatusEvent.ActorType.SYSTEM,
    )

    return report
