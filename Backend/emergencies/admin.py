
from django.contrib import admin

from .models import (
    EmergencyReport,
    EmergencyStatusEvent,
)


class EmergencyStatusEventInline(admin.TabularInline):

    model = EmergencyStatusEvent

    extra = 0

    can_delete = False

    readonly_fields = (
        "status",
        "message",
        "actor_type",
        "created_at",
    )

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(EmergencyReport)
class EmergencyReportAdmin(admin.ModelAdmin):

    list_display = (
        "public_id",
        "input_method",
        "incident_type",
        "severity",
        "processing_status",
        "case_status",
        "created_at",
    )

    list_filter = (
        "input_method",
        "incident_type",
        "severity",
        "processing_status",
        "case_status",
    )

    search_fields = (
        "description",
        "transcript",
        "address",
    )

    readonly_fields = (
        "public_id",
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
    )

    inlines = [EmergencyStatusEventInline]


@admin.register(EmergencyStatusEvent)
class EmergencyStatusEventAdmin(admin.ModelAdmin):

    list_display = (
        "report",
        "status",
        "actor_type",
        "created_at",
    )

    readonly_fields = (
        "report",
        "status",
        "message",
        "actor_type",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
