from django.shortcuts import render
from django.http import JsonResponse
# Create your views here.from django.http import JsonResponse


def home(request):
    return JsonResponse({
        "message": "Welcome to Emergency Assistance System",
        "services": [
            {
                "id": "find_hospital",
                "name": "Find Nearby Hospital"
            },
            {
                "id": "request_emergency",
                "name": "Request Emergency Assistance"
            }
        ]
    })
