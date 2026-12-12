from django.contrib import admin
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "provider_type", "organization_name", "phone", "created_at")
    list_filter = ("role", "provider_type")
    search_fields = ("user__username", "user__email", "organization_name", "phone")
