from django.contrib import admin

from .models import Facility, FacilityStatus, ProviderStaff, Unit


class FacilityStatusInline(admin.StackedInline):
    model = FacilityStatus
    extra = 0


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = (
        "name", "facility_type", "governorate", "district", "phone",
        "is_verified", "is_active", "source",
    )
    list_filter = ("facility_type", "governorate", "is_verified", "is_active", "source", "location_verification")
    search_fields = ("name", "alternate_names", "address", "phone", "place_id", "facility_code")
    list_editable = ("is_verified", "is_active")
    readonly_fields = ("created_at", "updated_at")
    inlines = [FacilityStatusInline]
    actions = ["mark_verified", "mark_inactive"]

    @admin.action(description="Mark selected facilities as verified")
    def mark_verified(self, request, queryset):
        queryset.update(is_verified=True)

    @admin.action(description="Mark selected facilities as inactive")
    def mark_inactive(self, request, queryset):
        queryset.update(is_active=False)


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ("callsign", "unit_type", "facility", "status", "last_seen")
    list_filter = ("unit_type", "status")
    search_fields = ("callsign", "facility__name")


@admin.register(ProviderStaff)
class ProviderStaffAdmin(admin.ModelAdmin):
    list_display = ("user", "facility", "staff_role", "is_approved", "created_at")
    list_filter = ("staff_role", "is_approved")
    list_editable = ("is_approved",)
    search_fields = ("user__username", "facility__name")
