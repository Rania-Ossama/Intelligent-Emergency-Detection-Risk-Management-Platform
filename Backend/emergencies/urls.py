from django.urls import path
from . import views

urlpatterns = [
    path("reports/", views.emergency_reports_list_create, name="emergency_reports_list_create"),
    path("reports/<uuid:public_id>/", views.emergency_report_detail, name="emergency_report_detail"),
    path(
        "reports/<uuid:public_id>/status/",
        views.emergency_report_status_update,
        name="emergency_report_status_update",
    ),
    path("transcribe/", views.emergency_transcribe_audio, name="emergency_transcribe_audio"),
]
