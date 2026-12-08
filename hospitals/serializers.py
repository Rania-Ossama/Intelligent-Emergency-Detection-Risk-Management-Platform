import math

from rest_framework import serializers
from locations.serializers import LocationSerializer


class NearbyHospitalSerializer(LocationSerializer):

    radius_km = serializers.FloatField(
        min_value=0.1,
        max_value=50,
        default=10
    )

    def validate(self, attrs):

        for field in ("latitude", "longitude", "radius_km"):

            if not math.isfinite(attrs[field]):

                raise serializers.ValidationError({
                    field: "A finite number is required."
                })

        return attrs