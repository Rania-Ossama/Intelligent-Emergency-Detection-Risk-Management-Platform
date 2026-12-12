

# Create your tests here.
from django.test import SimpleTestCase


class HomeTests(SimpleTestCase):

    def test_home_page(self):

        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(
            len(data["services"]), 2
        )

        self.assertEqual(
            data["services"][0]["id"],
            "find_hospital"
        )

        self.assertEqual(
            data["services"][1]["id"],
            "request_emergency"
        )