"""
The ONLY place that should create requests or change their status / location.
Going through these functions guarantees (1) only legal transitions happen and
(2) every change is written to StatusEvent in the same database transaction.

The person asking for help is anonymous: functions here never take or store personal data,
only the live data (message + location).
"""
from django.db import transaction
from django.utils import timezone

from .models import Dispatch, EmergencyRequest, LocationUpdate, StatusEvent

R = EmergencyRequest.Status
D = Dispatch.Status

REQUEST_TRANSITIONS = {
    R.PENDING: {R.ACCEPTED, R.REJECTED, R.CANCELLED, R.EXPIRED, R.FALSE_ALARM},
    R.ACCEPTED: {R.EN_ROUTE, R.CANCELLED, R.FALSE_ALARM},
    R.EN_ROUTE: {R.ARRIVED, R.CANCELLED, R.FALSE_ALARM},
    R.ARRIVED: {R.COMPLETED, R.CANCELLED, R.FALSE_ALARM},
    R.COMPLETED: set(),
    R.CANCELLED: set(),
    R.REJECTED: set(),
    R.EXPIRED: set(),
    R.FALSE_ALARM: set(),
}

# once a request reaches one of these it is finished: no more location updates, no more changes
TERMINAL_STATUSES = {R.COMPLETED, R.CANCELLED, R.REJECTED, R.EXPIRED, R.FALSE_ALARM}

DISPATCH_TRANSITIONS = {
    D.ASSIGNED: {D.ACCEPTED, D.REJECTED, D.CANCELLED},
    D.ACCEPTED: {D.EN_ROUTE, D.CANCELLED},
    D.EN_ROUTE: {D.ARRIVED, D.CANCELLED},
    D.ARRIVED: {D.COMPLETED, D.CANCELLED},
    D.COMPLETED: set(),
    D.REJECTED: set(),
    D.CANCELLED: set(),
}


class InvalidTransition(Exception):
    pass


class RequestClosed(Exception):
    """The request is already finished, so it no longer accepts location updates."""


@transaction.atomic
def create_request(latitude, longitude, *, message_text="", input_method="text",
                   suggested_category="", confirmed_category="", accuracy_m=None):
    """
    Called when a person sends an emergency. Needs only live data: a location, and optionally the
    message (typed text or voice transcript) and the category. Returns the request; hand its
    `public_id` back to the phone so it can check the status later.
    """
    req = EmergencyRequest.objects.create(
        latitude=latitude, longitude=longitude, location_accuracy_m=accuracy_m,
        message_text=message_text, input_method=input_method,
        suggested_category=suggested_category, confirmed_category=confirmed_category,
    )
    LocationUpdate.objects.create(request=req, latitude=latitude, longitude=longitude, accuracy_m=accuracy_m)
    StatusEvent.objects.create(request=req, from_status="", to_status=R.PENDING, note="Request created")
    return req


@transaction.atomic
def record_location(emergency_request, latitude, longitude, accuracy_m=None):
    """The person's phone reports a new position while the request is open."""
    req = EmergencyRequest.objects.select_for_update().get(pk=emergency_request.pk)
    if req.status in TERMINAL_STATUSES:
        raise RequestClosed(f"Request {req.pk} is {req.status}; it no longer accepts location updates.")
    now = timezone.now()
    LocationUpdate.objects.create(
        request=req, latitude=latitude, longitude=longitude, accuracy_m=accuracy_m, recorded_at=now
    )
    req.latitude, req.longitude, req.location_accuracy_m, req.location_updated_at = latitude, longitude, accuracy_m, now
    req.save(update_fields=["latitude", "longitude", "location_accuracy_m", "location_updated_at", "updated_at"])
    return req


@transaction.atomic
def change_request_status(emergency_request, new_status, actor=None, note="", dispatch=None):
    # lock the row so two responders cannot change the same request at the same moment
    req = EmergencyRequest.objects.select_for_update().get(pk=emergency_request.pk)
    old = req.status
    if new_status not in REQUEST_TRANSITIONS[old]:
        raise InvalidTransition(f"Request {req.pk}: cannot go from '{old}' to '{new_status}'.")
    req.status = new_status
    req.save(update_fields=["status", "updated_at"])
    StatusEvent.objects.create(
        request=req, dispatch=dispatch, from_status=old, to_status=new_status, actor=actor, note=note
    )
    return req


def cancel_by_requester(emergency_request):
    """The person pressed Cancel. They have no account, so there is no actor."""
    return change_request_status(emergency_request, R.CANCELLED, note="Cancelled by the person who asked for help")


def mark_false_alarm(emergency_request, actor):
    """A responder decides the request was not a real emergency (the system is anonymous, so this will happen)."""
    return change_request_status(emergency_request, R.FALSE_ALARM, actor=actor, note="Marked as a false alarm")


@transaction.atomic
def assign_facility(emergency_request, facility, dispatched_by=None, unit=None, eta_minutes=None, distance_km=None):
    """Create a Dispatch for a request and log it."""
    dispatch = Dispatch.objects.create(
        request=emergency_request, facility=facility, unit=unit, dispatched_by=dispatched_by,
        eta_minutes=eta_minutes, distance_km=distance_km,
    )
    StatusEvent.objects.create(
        request=emergency_request, dispatch=dispatch, from_status="", to_status=D.ASSIGNED,
        actor=dispatched_by, note=f"Assigned to {facility.name}",
    )
    return dispatch


_DISPATCH_TIMESTAMP = {D.ACCEPTED: "accepted_at", D.ARRIVED: "arrived_at", D.COMPLETED: "completed_at"}


@transaction.atomic
def change_dispatch_status(dispatch, new_status, actor=None, note=""):
    d = Dispatch.objects.select_for_update().get(pk=dispatch.pk)
    old = d.status
    if new_status not in DISPATCH_TRANSITIONS[old]:
        raise InvalidTransition(f"Dispatch {d.pk}: cannot go from '{old}' to '{new_status}'.")
    d.status = new_status
    fields = ["status"]
    stamp = _DISPATCH_TIMESTAMP.get(new_status)
    if stamp:
        setattr(d, stamp, timezone.now())
        fields.append(stamp)
    d.save(update_fields=fields)
    StatusEvent.objects.create(
        request=d.request, dispatch=d, from_status=old, to_status=new_status, actor=actor, note=note
    )
    return d
