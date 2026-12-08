
from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal

from .models import EmergencyReport
from .services import (
    create_emergency_report,
    change_case_status,
)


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

        self.assertEqual(
            report.case_status,
            EmergencyReport.CaseStatus.SUBMITTED
        )

        self.assertEqual(
            report.status_history.count(),
            1
        )

    def test_valid_status_transition(self):

        report = self.create_test_report()

        change_case_status(
            public_id=report.public_id,
            new_status=EmergencyReport.CaseStatus.ANALYSIS_COMPLETED,
            message="AI analysis completed."
        )

        report.refresh_from_db()

        self.assertEqual(
            report.case_status,
            EmergencyReport.CaseStatus.ANALYSIS_COMPLETED
        )

        self.assertEqual(
            report.status_history.count(),
            2
        )

    def test_invalid_status_transition(self):

        report = self.create_test_report()

        with self.assertRaises(ValidationError):

            change_case_status(
                public_id=report.public_id,
                new_status=(
                    EmergencyReport.CaseStatus.RECOMMENDATIONS_READY
                ),
                message="This transition should not be allowed."
            )

        report.refresh_from_db()

        self.assertEqual(
            report.case_status,
            EmergencyReport.CaseStatus.SUBMITTED
        )
