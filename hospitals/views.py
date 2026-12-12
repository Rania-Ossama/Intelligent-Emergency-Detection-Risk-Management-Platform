from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .serializers import NearbyHospitalSerializer
from .services import find_nearby_hospitals
from .repositories import get_hospital_by_id


@api_view(['POST'])
def nearby_hospitals(request):

    serializer = NearbyHospitalSerializer(
        data=request.data
    )

    if not serializer.is_valid():

        return Response(
            {
                "message": "Invalid search data",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    data = serializer.validated_data

    hospitals = find_nearby_hospitals(
        latitude=data["latitude"],
        longitude=data["longitude"],
        radius_km=data["radius_km"]
    )

    return Response(
        {
            "message": (
                "Nearby hospitals retrieved successfully"
                if hospitals
                else "No hospitals found within the search radius"
            ),
            "search_radius_km": data["radius_km"],
            "distance_type": "straight_line",
            "data_source": "database",
            "count": len(hospitals),
            "hospitals": hospitals
        },
        status=status.HTTP_200_OK
    )


@api_view(['GET'])
def hospital_details(request, hospital_id):

    hospital = get_hospital_by_id(hospital_id)

    if hospital is None:

        return Response(
            {
                "message": "Hospital not found"
            },
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(
        {
            "message": "Hospital retrieved successfully",
            "data_source": "database",
            "hospital": hospital
        },
        status=status.HTTP_200_OK
    )
# Create your views here.
