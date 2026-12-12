from rest_framework import serializers

from .models import EmergencyReport, EmergencyStatusEvent


class EmergencyStatusEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmergencyStatusEvent
        fields = [
            "id",
            "status",
            "message",
            "actor_type",
            "created_at",
        ]


class EmergencyReportDetailSerializer(serializers.ModelSerializer):
    status_history = EmergencyStatusEventSerializer(many=True, read_only=True)
    has_audio_file = serializers.SerializerMethodField()

    class Meta:
        model = EmergencyReport
        fields = [
            "public_id",
            "input_method",
            "description",
            "transcript",
            "has_audio_file",
            "latitude",
            "longitude",
            "address",
            "location_source",
            "incident_type",
            "severity",
            "classification_confidence",
            "required_services",
            "extracted_information",
            "processing_status",
            "case_status",
            "classification_model",
            "classification_version",
            "created_at",
            "updated_at",
            "status_history",
        ]

    def get_has_audio_file(self, obj):
        return bool(obj.audio_file)


class EmergencyReportCreateSerializer(serializers.Serializer):
    input_method = serializers.ChoiceField(
        choices=EmergencyReport.InputMethod.choices,
        default=EmergencyReport.InputMethod.TEXT,
    )
    description = serializers.CharField(required=False, allow_blank=True, default="")
    transcript = serializers.CharField(required=False, allow_blank=True, default="")
    audio_file = serializers.FileField(required=False, allow_null=True)
    latitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
    )
    longitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
    )
    address = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    location_source = serializers.ChoiceField(
        choices=EmergencyReport.LocationSource.choices,
        default=EmergencyReport.LocationSource.UNKNOWN,
        required=False,
    )
    language = serializers.CharField(max_length=10, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        input_method = attrs.get("input_method", EmergencyReport.InputMethod.TEXT)
        description = attrs.get("description", "").strip()
        transcript = attrs.get("transcript", "").strip()
        audio_file = attrs.get("audio_file")
        latitude = attrs.get("latitude")
        longitude = attrs.get("longitude")

        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError(
                "Latitude and longitude must both be provided or both be omitted."
            )

        if input_method == EmergencyReport.InputMethod.TEXT and not description:
            raise serializers.ValidationError(
                {"description": "Description is required for text emergency reports."}
            )

        if input_method == EmergencyReport.InputMethod.VOICE and not audio_file and not transcript and not description:
            raise serializers.ValidationError(
                {"audio_file": "Audio file or transcript is required for voice emergency reports."}
            )

        return attrs


class EmergencyStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=EmergencyReport.CaseStatus.choices)
    message = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")
    actor_type = serializers.ChoiceField(
        choices=EmergencyStatusEvent.ActorType.choices,
        default=EmergencyStatusEvent.ActorType.SYSTEM,
        required=False,
    )


class EmergencyAudioTranscribeSerializer(serializers.Serializer):
    audio_file = serializers.FileField()
    language = serializers.CharField(max_length=10, required=False, allow_blank=True, default="")
