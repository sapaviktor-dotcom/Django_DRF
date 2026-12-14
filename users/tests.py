from rest_framework.test import APITestCase
from rest_framework import status
from .models import User


class UserAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com",
            password="secret123",
            city="Москва",
        )

    def test_create_user(self):
        resp = self.client.post(
            "/users/",
            {
                "email": "new@example.com",
                "password": "password123",
                "city": "Казань",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", resp.data)
        self.assertTrue(User.objects.filter(email="new@example.com").exists())

    def test_retrieve_user(self):
        resp = self.client.get(f"/users/{self.user.id}/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["email"], "test@example.com")

    def test_update_user(self):
        resp = self.client.patch(
            f"/users/{self.user.id}/",
            {"city": "Санкт-Петербург"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.city, "Санкт-Петербург")

    def test_delete_user(self):
        resp = self.client.delete(f"/users/{self.user.id}/")
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(User.objects.filter(id=self.user.id).exists())