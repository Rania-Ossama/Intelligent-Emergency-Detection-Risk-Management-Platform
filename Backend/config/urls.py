from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/locations/", include("locations.urls")),
    path("api/v1/hospitals/", include("hospitals.urls")),
    path("api/v1/emergencies/", include("emergencies.urls")),
]
