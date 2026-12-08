from django.urls import path
from . import views


urlpatterns = [

    path(
        'validate/',
        views.validate_location,
        name='validate_location'
    ),

    path(
        'directions/',
        views.hospital_directions,
        name='hospital_directions'
    ),

]