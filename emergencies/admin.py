from django.contrib import admin

from .models import Dispatch, EmergencyRequest, LocationUpdate, StatusEvent


class LocationUpdateInline(admin.TabularInline):
    model = LocationUpdate
    extra = 0
    can_delete = False
    readonly_fields = ("latitude", "longitude", "accuracy_m", "recorded_at")

    def has_add_permission(self, request, obj=None):
        return False


class DispatchInline(admin.TabularInline):
    model = Dispatch
    extra = 0
    raw_id_fields = ("facility", "unit", "dispatched_by")


class StatusEventInline(admin.TabularInline):
    model = StatusEvent
    extra = 0
    can_delete = False
    readonly_fields = ("dispatch", "from_status", "to_status", "actor", "note", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(EmergencyRequest)
class EmergencyRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "status", "confirmed_category", "suggested_category", "input_method", "created_at", "scrubbed_at")
    list_filter = ("status", "confirmed_category", "input_method")
    search_fields = ("message_text",)
    readonly_fields = ("public_id", "created_at", "updated_at", "location_updated_at", "scrubbed_at")
    inlines = [LocationUpdateInline, DispatchInline, StatusEventInline]
    date_hierarchy = "created_at"


@admin.register(Dispatch)
class DispatchAdmin(admin.ModelAdmin):
    list_display = ("id", "request", "facility", "status", "eta_minutes", "assigned_at")
    list_filter = ("status",)
    raw_id_fields = ("request", "facility", "unit", "dispatched_by")


@admin.register(StatusEvent)
class StatusEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "request", "from_status", "to_status", "actor")
    list_filter = ("to_status",)
    readonly_fields = [f.name for f in StatusEvent._meta.fields]

    def has_add_permission(self, request):
        return False
