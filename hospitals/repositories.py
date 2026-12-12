"""
Data-access layer for facilities.

services.py, views.py and locations/services.py only ever call the functions in this file,
so the rest of the backend does not care whether data comes from a mock list or a database.
Every function returns plain dicts with (at least) the keys the README requires:
id, name, address, latitude, longitude, phone.
"""
import math

from django.conf import settings

from .models import Facility

KM_PER_DEGREE_LATITUDE = 111.32


def _visible_facilities():
    """Facilities the API may show: active ones, and only verified ones unless the dev flag is on."""
    qs = Facility.objects.filter(is_active=True)
    if not getattr(settings, "SHOW_UNVERIFIED_FACILITIES", False):
        qs = qs.filter(is_verified=True)
    return qs


def _to_dict(facility):
    return {
        "id": facility.id,
        "name": facility.name,
        "address": facility.address,
        "latitude": facility.latitude,
        "longitude": facility.longitude,
        "phone": facility.phone or None,   # the API has always returned null for "no phone"
        # extra information the frontend may use (adding keys does not break existing code)
        "facility_type": facility.facility_type,
        "governorate": facility.governorate,
        "district": facility.district,
        "specialty_tags": facility.specialty_tags,
        "is_verified": facility.is_verified,
    }


def get_all_hospitals(facility_type=Facility.FacilityType.HOSPITAL):
    qs = _visible_facilities()
    if facility_type:
        qs = qs.filter(facility_type=facility_type)
    return [_to_dict(f) for f in qs]


def get_hospital_by_id(hospital_id, facility_type=Facility.FacilityType.HOSPITAL):
    qs = _visible_facilities().filter(pk=hospital_id)
    if facility_type:
        qs = qs.filter(facility_type=facility_type)
    facility = qs.first()
    return _to_dict(facility) if facility else None


def get_facilities_near(latitude, longitude, radius_km, facility_type=None):
    """
    Candidates inside a bounding box around the point. The database does this cheaply using
    the (type, active, latitude, longitude) index; the caller then computes the exact
    distance (Haversine) only for these few rows instead of for every facility in Egypt.
    The box is slightly larger than the circle, so no facility inside the radius is missed.
    """
    delta_lat = radius_km / KM_PER_DEGREE_LATITUDE
    cos_lat = max(math.cos(math.radians(latitude)), 0.01)
    delta_lon = radius_km / (KM_PER_DEGREE_LATITUDE * cos_lat)

    qs = _visible_facilities().filter(
        latitude__gte=latitude - delta_lat,
        latitude__lte=latitude + delta_lat,
        longitude__gte=longitude - delta_lon,
        longitude__lte=longitude + delta_lon,
    )
    if facility_type:
        qs = qs.filter(facility_type=facility_type)
    # no ORDER BY: the caller sorts by exact distance anyway
    return [_to_dict(f) for f in qs.order_by()]


def get_hospitals_near(latitude, longitude, radius_km):
    return get_facilities_near(
        latitude, longitude, radius_km, facility_type=Facility.FacilityType.HOSPITAL
    )
