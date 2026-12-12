"""Shared helpers for tests: the five demo hospitals from the old mock data, now as real database rows."""
from .models import Facility

DEMO_HOSPITALS = [
    ("Demo Hospital A", "Dokki, Giza", 30.0385, 31.2118),
    ("Demo Hospital B", "Mohandessin, Giza", 30.0561, 31.2001),
    ("Demo Hospital C", "Agouza, Giza", 30.0502, 31.2185),
    ("Demo Hospital D", "Downtown, Cairo", 30.0444, 31.2357),
    ("Demo Hospital E", "Maadi, Cairo", 29.9602, 31.2569),
]


def create_demo_hospitals(**overrides):
    """Returns {"A": Facility, ..., "E": Facility}. Never rely on hard-coded ids: PostgreSQL ids keep growing between tests."""
    out = {}
    for name, address, lat, lon in DEMO_HOSPITALS:
        fields = dict(
            name=name, address=address, latitude=lat, longitude=lon,
            facility_type=Facility.FacilityType.HOSPITAL, is_verified=True, is_active=True,
        )
        fields.update(overrides)
        out[name[-1]] = Facility.objects.create(**fields)
    return out
