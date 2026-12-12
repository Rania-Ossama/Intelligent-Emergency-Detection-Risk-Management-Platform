from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APITestCase
import tempfile

from .models import EmergencyReport
from .services import change_case_status, create_emergency_report


class EmergencyReportServiceTests(TestCase):

    def create_test_report(self):
        return create_emergency_report(
            input_method=EmergencyReport.InputMethod.TEXT,
            description="A road accident involving two vehicles.",
            latitude=Decimal("30.044400"),
            longitude=Decimal("31.235700"),
            address="Cairo, Egypt",
            location_source=EmergencyReport.LocationSource.GPS,
        )

    def test_create_emergency_report(self):
        report = self.create_test_report()
        self.assertIsNotNone(report.public_id)
        self.assertEqual(report.case_status, EmergencyReport.CaseStatus.SUBMITTED)
        self.assertEqual(report.status_history.count(), 1)

    def test_valid_status_transition(self):
        report = self.create_test_report()
        change_case_status(
            public_id=report.public_id,
            new_status=EmergencyReport.CaseStatus.ANALYSIS_COMPLETED,
            message="AI analysis completed.",
        )
        report.refresh_from_db()
        self.assertEqual(report.case_status, EmergencyReport.CaseStatus.ANALYSIS_COMPLETED)
        self.assertEqual(report.status_history.count(), 2)

    def test_invalid_status_transition(self):
        report = self.create_test_report()
        with self.assertRaises(ValidationError):
            change_case_status(
                public_id=report.public_id,
                new_status=EmergencyReport.CaseStatus.RECOMMENDATIONS_READY,
                message="This transition should not be allowed.",
            )
        report.refresh_from_db()
        self.assertEqual(report.case_status, EmergencyReport.CaseStatus.SUBMITTED)


class EmergencyApiTests(APITestCase):
    def test_submit_list_detail_and_transition_text_report(self):
        create_payload = {
            "input_method": "text",
            "description": "Traffic collision near Ramses Square with injuries.",
            "latitude": "30.060900",
            "longitude": "31.249700",
            "address": "Ramses Square, Cairo",
            "location_source": "gps",
        }
        create_res = self.client.post("/api/v1/emergencies/reports/", create_payload, format="json")
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        public_id = create_res.data["report"]["public_id"]

        list_res = self.client.get("/api/v1/emergencies/reports/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data["count"], 1)

        detail_res = self.client.get(f"/api/v1/emergencies/reports/{public_id}/")
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_res.data["report"]["case_status"], "submitted")

        patch_res = self.client.patch(
            f"/api/v1/emergencies/reports/{public_id}/status/",
            {"status": "analysis_completed", "message": "Classified as road_accident"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["report"]["case_status"], "analysis_completed")

        bad_patch = self.client.patch(
            f"/api/v1/emergencies/reports/{public_id}/status/",
            {"status": "contact_action_initiated"},
            format="json",
        )
        self.assertEqual(bad_patch.status_code, status.HTTP_400_BAD_REQUEST)

    def test_submit_voice_report_with_valid_wav_header(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                wav_bytes = b"RIFF\x24\x00\x00\x00WAVEfmt "
                audio = SimpleUploadedFile("help.wav", wav_bytes, content_type="audio/wav")
                res = self.client.post(
                    "/api/v1/emergencies/reports/",
                    {
                        "input_method": "voice",
                        "audio_file": audio,
                        "address": "Dokki, Giza",
                        "location_source": "address",
                    },
                    format="multipart",
                )
                self.assertEqual(res.status_code, status.HTTP_201_CREATED)
                self.assertEqual(res.data["report"]["input_method"], "voice")
                self.assertTrue(res.data["report"]["has_audio_file"])
