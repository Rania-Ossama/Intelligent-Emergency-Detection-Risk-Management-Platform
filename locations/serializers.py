import math

from rest_framework import serializers


class LocationSerializer(serializers.Serializer):

    latitude = serializers.FloatField(
        min_value=-90,
        max_value=90
    )

    longitude = serializers.FloatField(
        min_value=-180,
        max_value=180
    )

    def validate(self, attrs):

        for field in ("latitude", "longitude"):

            if not math.isfinite(attrs[field]):

                raise serializers.ValidationError({
                    field: "A finite number is required."
                })

        return attrs


class DirectionsSerializer(LocationSerializer):

    hospital_id = serializers.IntegerField(
        min_value=1
    )