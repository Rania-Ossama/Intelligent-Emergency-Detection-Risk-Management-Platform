import requests

from django.conf import settings


class RoutingServiceError(Exception):
    pass


class RouteNotFoundError(Exception):
    pass


def get_driving_route(
    origin_lat,
    origin_lon,
    destination_lat,
    destination_lon
):

    coordinates = (
        f"{origin_lon},{origin_lat};"
        f"{destination_lon},{destination_lat}"
    )

    url = (
        f"{settings.OSRM_BASE_URL.rstrip('/')}"
        f"/route/v1/driving/{coordinates}"
    )

    params = {
        "overview": "full",
        "geometries": "geojson",
        "steps": "true"
    }

    try:

        response = requests.get(
            url,
            params=params,
            timeout=settings.OSRM_TIMEOUT
        )

        data = response.json()

        if data.get("code") in ("NoRoute", "NoSegment"):
            raise RouteNotFoundError(
                "No driving route found."
            )

        response.raise_for_status()

        if data.get("code") != "Ok":
            raise RoutingServiceError(
                "Routing service returned an error."
            )

        routes = data.get("routes", [])

        if not routes:
            raise RouteNotFoundError(
                "No driving route found."
            )

        route = routes[0]

        steps = []

        for leg in route.get("legs", []):
            for step in leg.get("steps", []):
                steps.append({
                    "road_name": step.get("name", ""),
                    "distance_m": step["distance"],
                    "duration_seconds": step["duration"],
                    "maneuver": step["maneuver"]
                })

        return {
            "distance_km": round(
                route["distance"] / 1000, 2
            ),
            "duration_minutes": round(
                route["duration"] / 60, 2
            ),
            "geometry": route["geometry"],
            "steps": steps
        }

    except (requests.RequestException, ValueError,
            KeyError, TypeError, AttributeError) as error:

        raise RoutingServiceError(
            "Unable to retrieve route information."
        ) from error