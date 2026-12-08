from hospitals.repositories import get_hospital_by_id
from integrations.maps_client import get_driving_route


class HospitalNotFoundError(Exception):
    pass


def get_hospital_directions(
    latitude,
    longitude,
    hospital_id
):

    hospital = get_hospital_by_id(hospital_id)

    if hospital is None:

        raise HospitalNotFoundError(
            "Hospital not found."
        )

    route = get_driving_route(
        origin_lat=latitude,
        origin_lon=longitude,
        destination_lat=hospital["latitude"],
        destination_lon=hospital["longitude"]
    )

    return {
        "hospital": hospital,
        "origin": {
            "latitude": latitude,
            "longitude": longitude
        },
        "destination": {
            "latitude": hospital["latitude"],
            "longitude": hospital["longitude"]
        },
        "travel_mode": "driving",
        "route": route
    }