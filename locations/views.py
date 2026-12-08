from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .serializers import (
    LocationSerializer,
    DirectionsSerializer
)

from .services import (
    get_hospital_directions,
    HospitalNotFoundError
)

from integrations.maps_client import (
    RoutingServiceError,
    RouteNotFoundError
)


@api_view(['POST'])
def validate_location(request):

    serializer = LocationSerializer(
        data=request.data
    )

    if serializer.is_valid():

        return Response(
            {
                "message": "Location validated successfully",
                "location": serializer.validated_data
            },
            status=status.HTTP_200_OK
        )

    return Response(
        {
            "message": "Invalid location",
            "errors": serializer.errors
        },
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['POST'])
def hospital_directions(request):

    serializer = DirectionsSerializer(
        data=request.data
    )

    if not serializer.is_valid():

        return Response(
            {
                "message": "Invalid directions data",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    data = serializer.validated_data

    try:

        directions = get_hospital_directions(
            latitude=data["latitude"],
            longitude=data["longitude"],
            hospital_id=data["hospital_id"]
        )

        return Response(
            {
                "message": "Route retrieved successfully",
                "data_source": "mock",
                **directions
            },
            status=status.HTTP_200_OK
        )

    except HospitalNotFoundError:

        return Response(
            {"message": "Hospital not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    except RouteNotFoundError:

        return Response(
            {"message": "No driving route found"},
            status=status.HTTP_404_NOT_FOUND
        )

    except RoutingServiceError:

        return Response(
            {
                "message": "Routing service is unavailable"
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )