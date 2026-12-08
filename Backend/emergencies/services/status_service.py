
from django.core.exceptions import ValidationError
from django.db import transaction

from emergencies.models import (
    EmergencyReport,
    EmergencyStatusEvent,
)


# Define the allowed status transitions.
# A case cannot move to an arbitrary status.

ALLOWED_TRANSITIONS = {
    EmergencyReport.CaseStatus.SUBMITTED: {
        EmergencyReport.CaseStatus.ANALYSIS_COMPLETED,
        EmergencyReport.CaseStatus.CLOSED,
    },

    EmergencyReport.CaseStatus.ANALYSIS_COMPLETED: {
        EmergencyReport.CaseStatus.RECOMMENDATIONS_READY,
        EmergencyReport.CaseStatus.CLOSED,
    },

    EmergencyReport.CaseStatus.RECOMMENDATIONS_READY: {
        EmergencyReport.CaseStatus.CONTACT_ACTION_INITIATED,
        EmergencyReport.CaseStatus.CLOSED,
    },

    EmergencyReport.CaseStatus.CONTACT_ACTION_INITIATED: {
        EmergencyReport.CaseStatus.CLOSED,
    },

    EmergencyReport.CaseStatus.CLOSED: set(),
}


@transaction.atomic
def change_case_status(
    *,
    public_id,
    new_status,
    message="",
    actor_type=EmergencyStatusEvent.ActorType.SYSTEM,
):
    """
    Change an emergency case status while preserving its history.

    Uses the State Machine pattern to enforce valid transitions.
    """

    # Lock the report while its status is being changed.
    try:
        report = EmergencyReport.objects.select_for_update().get(
            public_id=public_id
        )
    except EmergencyReport.DoesNotExist as exc:
        raise ValidationError(
            "Emergency report was not found."
        ) from exc

    valid_statuses = {
        value for value, label
        in EmergencyReport.CaseStatus.choices
    }

    if new_status not in valid_statuses:
        raise ValidationError("Invalid emergency case status.")

    # Repeating the current status should not create duplicate events.
    if report.case_status == new_status:
        return report

    allowed_statuses = ALLOWED_TRANSITIONS[report.case_status]

    if new_status not in allowed_statuses:
        raise ValidationError(
            f"Cannot change case status from "
            f"{report.case_status} to {new_status}."
        )

    # Update the current status.
    report.case_status = new_status

    report.save(
        update_fields=["case_status", "updated_at"]
    )

    # Record the status transition.
    event = EmergencyStatusEvent(
        report=report,
        status=new_status,
        message=message,
        actor_type=actor_type,
    )

    event.full_clean()
    event.save()

    return report
