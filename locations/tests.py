from unittest.mock import patch

from rest_framework.test import APISimpleTestCase, APITestCase

from hospitals.testing import create_demo_hospitals

from integrations.maps_client import (
    RoutingServiceError,
    RouteNotFoundError
)


class LocationTests(APISimpleTestCase):

    def test_valid_location(self):

        response = self.client.post(
            '/api/v1/locations/validate/',
            {
                "latitude": 30.0444,
                "longitude": 31.2357
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)


    def test_invalid_location(self):

        response = self.client.post(
            '/api/v1/locations/validate/',
            {
                "latitude": 150,
                "longitude": 31.2357
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)


    def test_missing_location(self):

        response = self.client.post(
            '/api/v1/locations/validate/',
            {
                "latitude": 30.0444
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)


class DirectionsTests(APITestCase):
    # Needs the database now: hospitals are real rows, so we create them instead of
    # relying on the old hard-coded mock id 2 (ids are not predictable in PostgreSQL).

    @classmethod
    def setUpTestData(cls):
        cls.hospitals = create_demo_hospitals()

    def setUp(self):

        self.url = '/api/v1/locations/directions/'

        self.data = {
            "latitude": 30.0444,
            "longitude": 31.2357,
            "hospital_id": self.hospitals["B"].id      # Demo Hospital B: 30.0561, 31.2001
        }


    @patch('locations.services.get_driving_route')
    def test_valid_directions(self, mock_route):

        mock_route.return_value = {
            "distance_km": 5.2,
            "duration_minutes": 12.5,
            "geometry": {
                "type": "LineString",
                "coordinates": [
                    [31.2357, 30.0444],
                    [31.2001, 30.0561]
                ]
            },
            "steps": []
        }

        response = self.client.post(
            self.url,
            self.data,
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["route"]["distance_km"],
            5.2
        )

        mock_route.assert_called_once_with(
            origin_lat=30.0444,
            origin_lon=31.2357,
            destination_lat=30.0561,
            destination_lon=31.2001
        )


    def test_invalid_directions(self):

        self.data["latitude"] = 150

        response = self.client.post(
            self.url,
            self.data,
            format='json'
        )

        self.assertEqual(response.status_code, 400)


    def test_hospital_not_found(self):

        self.data["hospital_id"] = 99999999

        response = self.client.post(
            self.url,
            self.data,
            format='json'
        )

        self.assertEqual(response.status_code, 404)


    @patch('locations.services.get_driving_route')
    def test_routing_service_failure(self, mock_route):

        mock_route.side_effect = RoutingServiceError()

        response = self.client.post(
            self.url,
            self.data,
            format='json'
        )

        self.assertEqual(response.status_code, 503)


    @patch('locations.services.get_driving_route')
    def test_route_not_found(self, mock_route):

        mock_route.side_effect = RouteNotFoundError()

        response = self.client.post(
            self.url,
            self.data,
            format='json'
        )

        self.assertEqual(response.status_code, 404)

# Create your tests here.
