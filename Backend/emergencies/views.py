from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import EmergencyReport
from .serializers import (
    EmergencyAudioTranscribeSerializer,
    EmergencyReportCreateSerializer,
    EmergencyReportDetailSerializer,
    EmergencyStatusUpdateSerializer,
)
from .services import change_case_status, create_emergency_report, transcribe_uploaded_audio
from .services.audio_validation_service import validate_audio_upload
from .strategies.speech_to_text.faster_whisper_strategy import TranscriptionError


def _format_validation_error(exc):
    # normalize django ValidationError payload for consistent drf responses
    if hasattr(exc, "message_dict"):
        return exc.message_dict
    return exc.messages


@api_view(["GET", "POST"])
def emergency_reports_list_create(request):
    """List emergency reports or submit a new text/voice emergency report."""
    if request.method == "GET":
        queryset = EmergencyReport.objects.prefetch_related("status_history").all()

        case_status = request.query_params.get("case_status")
        if case_status:
            queryset = queryset.filter(case_status=case_status)

        incident_type = request.query_params.get("incident_type")
        if incident_type:
            queryset = queryset.filter(incident_type=incident_type)

        severity = request.query_params.get("severity")
        if severity:
            queryset = queryset.filter(severity=severity)

        serializer = EmergencyReportDetailSerializer(queryset, many=True)
        return Response(
            {
                "message": "Emergency reports retrieved successfully",
                "count": len(serializer.data),
                "reports": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    serializer = EmergencyReportCreateSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"message": "Invalid emergency report data", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    audio_file = data.get("audio_file")
    transcript = data.get("transcript", "").strip()
    transcription_warning = ""

    if audio_file is not None:
        try:
            validate_audio_upload(audio_file)
        except DjangoValidationError as exc:
            return Response(
                {"message": "Invalid audio upload", "errors": _format_validation_error(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not transcript:
            try:
                lang = data.get("language", "").strip() or None
                stt_result = transcribe_uploaded_audio(audio_file, language=lang)
                transcript = stt_result.text
            except (DjangoValidationError, TranscriptionError) as exc:
                # keep report creation operational when stt engine is unavailable locally
                transcription_warning = str(exc)

    try:
        report = create_emergency_report(
            input_method=data["input_method"],
            description=data.get("description", ""),
            transcript=transcript,
            audio_file=audio_file,
            latitude=data.get("latitude"),
            longitude=data.get("longitude"),
            address=data.get("address", ""),
            location_source=data.get("location_source", EmergencyReport.LocationSource.UNKNOWN),
        )
    except DjangoValidationError as exc:
        return Response(
            {"message": "Could not create emergency report", "errors": _format_validation_error(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if transcription_warning:
        report.processing_status = EmergencyReport.ProcessingStatus.NEEDS_REVIEW
        report.extracted_information = {
            **report.extracted_information,
            "transcription_note": transcription_warning,
        }
        report.save(update_fields=["processing_status", "extracted_information", "updated_at"])

    payload = {
        "message": "Emergency report submitted successfully",
        "report": EmergencyReportDetailSerializer(report).data,
    }
    if transcription_warning:
        payload["transcription_warning"] = transcription_warning

    return Response(payload, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def emergency_report_detail(request, public_id):
    """Retrieve a single emergency report and its status history by public UUID."""
    report = (
        EmergencyReport.objects.prefetch_related("status_history")
        .filter(public_id=public_id)
        .first()
    )
    if report is None:
        return Response(
            {"message": "Emergency report not found"},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response(
        {
            "message": "Emergency report retrieved successfully",
            "report": EmergencyReportDetailSerializer(report).data,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["PATCH"])
def emergency_report_status_update(request, public_id):
    """Advance an emergency report's case status along allowed state transitions."""
    serializer = EmergencyStatusUpdateSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"message": "Invalid status update payload", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    try:
        report = change_case_status(
            public_id=public_id,
            new_status=data["status"],
            message=data.get("message", ""),
            actor_type=data.get("actor_type"),
        )
    except EmergencyReport.DoesNotExist:
        return Response(
            {"message": "Emergency report not found"},
            status=status.HTTP_404_NOT_FOUND,
        )
    except DjangoValidationError as exc:
        return Response(
            {"message": "Status transition not allowed", "errors": _format_validation_error(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response(
        {
            "message": "Emergency status updated successfully",
            "report": EmergencyReportDetailSerializer(report).data,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
def emergency_transcribe_audio(request):
    """Validate and transcribe an uploaded emergency voice recording."""
    serializer = EmergencyAudioTranscribeSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"message": "Invalid audio payload", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    uploaded_file = serializer.validated_data["audio_file"]
    language = serializer.validated_data.get("language", "").strip() or None

    try:
        result = transcribe_uploaded_audio(uploaded_file, language=language)
    except DjangoValidationError as exc:
        return Response(
            {"message": "Invalid audio file", "errors": _format_validation_error(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except TranscriptionError as exc:
        return Response(
            {"message": str(exc)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response(
        {
            "message": "Audio transcribed successfully",
            "transcript": result.text,
            "detected_language": result.detected_language,
            "duration_seconds": result.duration_seconds,
        },
        status=status.HTTP_200_OK,
    )
