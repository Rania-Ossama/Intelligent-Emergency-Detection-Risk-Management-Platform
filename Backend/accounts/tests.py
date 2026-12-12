from rest_framework import status
from rest_framework.test import APITestCase


class AccountsApiTests(APITestCase):
    def test_register_requester_login_me_and_logout(self):
        register_payload = {
            "username": "sara_cairo",
            "email": "sara@example.com",
            "password": "StrongPassword123",
            "first_name": "Sara",
            "last_name": "Hassan",
            "role": "emergency_requester",
            "phone": "01000000001",
        }
        res = self.client.post("/api/v1/auth/register/", register_payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn("token", res.data)
        self.assertEqual(res.data["user"]["role"], "emergency_requester")

        login_res = self.client.post(
            "/api/v1/auth/login/",
            {"identifier": "sara@example.com", "password": "StrongPassword123"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        token = login_res.data["token"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        me_res = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data["user"]["username"], "sara_cairo")

        logout_res = self.client.post("/api/v1/auth/logout/")
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

        me_after = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me_after.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_register_provider_requires_type_and_org(self):
        bad_res = self.client.post(
            "/api/v1/auth/register/",
            {
                "username": "provider1",
                "password": "StrongPassword123",
                "role": "emergency_provider",
            },
            format="json",
        )
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

        good_res = self.client.post(
            "/api/v1/auth/register/",
            {
                "username": "cairo_ambulance",
                "password": "StrongPassword123",
                "role": "emergency_provider",
                "provider_type": "ambulance",
                "organization_name": "Egyptian Ambulance Authority - Cairo",
            },
            format="json",
        )
        self.assertEqual(good_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(good_res.data["user"]["provider_type"], "ambulance")
