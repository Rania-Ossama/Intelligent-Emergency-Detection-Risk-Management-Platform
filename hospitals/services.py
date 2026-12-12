import math

from .repositories import get_hospitals_near


def calculate_distance(lat1, lon1, lat2, lon2):

    R = 6371.0

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    a = max(0.0, min(1.0, a))

    c = 2 * math.asin(math.sqrt(a))

    return R * c
def find_nearby_hospitals(latitude, longitude, radius_km=10):

    # the database narrows the search to a box around the user; we then compute exact distances
    hospitals = get_hospitals_near(latitude, longitude, radius_km)

    nearby_hospitals = []

    for hospital in hospitals:

        distance = calculate_distance(
            latitude,
            longitude,
            hospital["latitude"],
            hospital["longitude"]
        )

        if distance <= radius_km:

            hospital_data = hospital.copy()

            hospital_data["distance_km"] = distance

            nearby_hospitals.append(hospital_data)

    nearby_hospitals.sort(
        key=lambda hospital: hospital["distance_km"]
    )

    for hospital in nearby_hospitals:
        hospital["distance_km"] = round(
            hospital["distance_km"], 2
        )

    return nearby_hospitals