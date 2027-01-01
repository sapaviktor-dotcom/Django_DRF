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
            password="Str0ngPass!123",
            city="Москва",
        )
        self.client.force_authenticate(user=self.user)

    def test_register_user(self):
        self.client.force_authenticate(user=None)
        resp = self.client.post(
            "/users/register/",
            {
                "email": "new@example.com",
                "password": "Str0ngPass!123",
                "password2": "Str0ngPass!123",
                "city": "Казань",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email="new@example.com").exists())

    def test_register_duplicate_email(self):
        self.client.force_authenticate(user=None)
        resp = self.client.post(
            "/users/register/",
            {
                "email": "test@example.com",
                "password": "Str0ngPass!123",
                "password2": "Str0ngPass!123",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_password_mismatch(self):
        self.client.force_authenticate(user=None)
        resp = self.client.post(
            "/users/register/",
            {
                "email": "new2@example.com",
                "password": "Str0ngPass!123",
                "password2": "OtherPass!123",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_retrieve_own_profile(self):
        resp = self.client.get(f"/users/{self.user.id}/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["email"], "test@example.com")
        self.assertIn("payments", resp.data)

    def test_retrieve_foreign_profile_public_only(self):
        other = User.objects.create_user(
            email="other@example.com", password="Str0ngPass!123", city="Казань"
        )
        resp = self.client.get(f"/users/{other.id}/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["email"], "other@example.com")
        self.assertNotIn("payments", resp.data)
        self.assertNotIn("password", resp.data)

    def test_update_own_profile(self):
        resp = self.client.patch(
            f"/users/{self.user.id}/",
            {"city": "Санкт-Петербург"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.city, "Санкт-Петербург")

    def test_cannot_update_foreign_profile(self):
        other = User.objects.create_user(
            email="other2@example.com", password="Str0ngPass!123"
        )
        resp = self.client.patch(
            f"/users/{other.id}/",
            {"city": "Псков"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_own_profile(self):
        resp = self.client.delete(f"/users/{self.user.id}/")
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(User.objects.filter(id=self.user.id).exists())

    def test_unauthorized_access_denied(self):
        self.client.force_authenticate(user=None)
        resp = self.client.get(f"/users/{self.user.id}/")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)


class PaymentAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email="payer@example.com", password="Str0ngPass!123"
        )
        self.other_user = User.objects.create_user(
            email="other@example.com", password="Str0ngPass!123"
        )
        self.client.force_authenticate(user=self.user)

        self.course = Course.objects.create(
            title="Курс для платежа",
            description="Описание",
            owner=self.user,
        )
        self.lesson = Lesson.objects.create(
            title="Урок для платежа",
            description="Описание",
            course=self.course,
            owner=self.user,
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

    def test_payments_read_only(self):
        resp = self.client.post(
            "/users/payments/",
            {
                "user": self.user.id,
                "amount": "100.00",
                "method": "cash",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)