from rest_framework.test import APISimpleTestCase

from .services import calculate_distance
from .repositories import get_hospital_by_id


class HospitalTests(APISimpleTestCase):

    def test_same_location_distance(self):

        distance = calculate_distance(
            30.0444,
            31.2357,
            30.0444,
            31.2357
        )

        self.assertAlmostEqual(distance, 0)


    def test_repository(self):

        hospital = get_hospital_by_id(2)

        self.assertEqual(hospital["id"], 2)


    def test_nearby_hospitals(self):

        response = self.client.post(
            '/api/v1/hospitals/nearby/',
            {
                "latitude": 30.0444,
                "longitude": 31.2357,
                "radius_km": 5
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["count"], 4)

        distances = [
            hospital["distance_km"]
            for hospital in data["hospitals"]
        ]

        self.assertEqual(
            distances,
            sorted(distances)
        )

        self.assertTrue(
            all(distance <= 5 for distance in distances)
        )


    def test_invalid_coordinates(self):

        response = self.client.post(
            '/api/v1/hospitals/nearby/',
            {
                "latitude": 150,
                "longitude": 31.2357
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)


    def test_invalid_radius(self):

        response = self.client.post(
            '/api/v1/hospitals/nearby/',
            {
                "latitude": 30.0444,
                "longitude": 31.2357,
                "radius_km": -5
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)


    def test_no_nearby_hospitals(self):

        response = self.client.post(
            '/api/v1/hospitals/nearby/',
            {
                "latitude": 0,
                "longitude": 0,
                "radius_km": 5
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["count"], 0
        )


    def test_hospital_details(self):

        response = self.client.get(
            '/api/v1/hospitals/2/'
        )

        self.assertEqual(response.status_code, 200)


    def test_hospital_not_found(self):

        response = self.client.get(
            '/api/v1/hospitals/100/'
        )

        self.assertEqual(response.status_code, 404)

# Create your tests here.
