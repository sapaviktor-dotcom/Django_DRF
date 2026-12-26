from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status

from .models import User, Payment
from materials.models import Course, Lesson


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


class PaymentAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email="payer@example.com",
            password="secret123",
        )
        self.other_user = User.objects.create_user(
            email="other@example.com",
            password="secret123",
        )

        self.course = Course.objects.create(
            title="Курс для платежа",
            description="Описание",
            owner=self.user,
        )
        self.lesson = Lesson.objects.create(
            title="Урок для платежа",
            description="Описание",
            course=self.course,
        )

        now = timezone.now()
        self.payment_course_transfer = Payment.objects.create(
            user=self.user,
            payment_date=now - timedelta(days=10),
            course=self.course,
            lesson=None,
            amount="9900.00",
            method=Payment.MethodChoices.TRANSFER,
        )
        self.payment_lesson_cash = Payment.objects.create(
            user=self.user,
            payment_date=now - timedelta(days=2),
            course=None,
            lesson=self.lesson,
            amount="1500.00",
            method=Payment.MethodChoices.CASH,
        )

    def test_list_payments(self):
        resp = self.client.get("/users/payments/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 2)

    def test_filter_by_course(self):
        resp = self.client.get(f"/users/payments/?course={self.course.id}")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["id"], self.payment_course_transfer.id)

    def test_filter_by_lesson(self):
        resp = self.client.get(f"/users/payments/?lesson={self.lesson.id}")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["id"], self.payment_lesson_cash.id)

    def test_filter_by_method_cash(self):
        resp = self.client.get("/users/payments/?method=cash")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["id"], self.payment_lesson_cash.id)

    def test_filter_by_method_transfer(self):
        resp = self.client.get("/users/payments/?method=transfer")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["id"], self.payment_course_transfer.id)

    def test_ordering_asc_by_payment_date(self):
        resp = self.client.get("/users/payments/?ordering=payment_date")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in resp.data]
        self.assertEqual(
            ids,
            [self.payment_course_transfer.id, self.payment_lesson_cash.id],
        )

    def test_ordering_desc_by_payment_date(self):
        resp = self.client.get("/users/payments/?ordering=-payment_date")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in resp.data]
        self.assertEqual(
            ids,
            [self.payment_lesson_cash.id, self.payment_course_transfer.id],
        )

    def test_default_ordering_desc(self):
        resp = self.client.get("/users/payments/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in resp.data]
        self.assertEqual(
            ids,
            [self.payment_lesson_cash.id, self.payment_course_transfer.id],
        )

    def test_combined_filters(self):
        resp = self.client.get(
            f"/users/payments/?method=cash&lesson={self.lesson.id}"
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["id"], self.payment_lesson_cash.id)

    def test_user_profile_contains_payments_history(self):
        resp = self.client.get(f"/users/{self.user.id}/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("payments", resp.data)
        self.assertEqual(len(resp.data["payments"]), 2)
        payment_ids = {p["id"] for p in resp.data["payments"]}
        self.assertEqual(
            payment_ids,
            {self.payment_course_transfer.id, self.payment_lesson_cash.id},
        )

    def test_user_without_payments_has_empty_history(self):
        resp = self.client.get(f"/users/{self.other_user.id}/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["payments"], [])