from django.urls import path
from . import views


urlpatterns = [

    path(
        'nearby/',
        views.nearby_hospitals,
        name='nearby_hospitals'
    ),

    path(
        '<int:hospital_id>/',
        views.hospital_details,
        name='hospital_details'
    ),

]