from django.contrib.auth.models import Group
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework.fields import SerializerMethodField

from .models import Course, Lesson, Subscription
from .serializers import CourseSerializer
from users.models import User


class CourseLessonAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email="owner@example.com", password="Str0ngPass!123"
        )
        self.other = User.objects.create_user(
            email="other@example.com", password="Str0ngPass!123"
        )
        self.moderator = User.objects.create_user(
            email="moder@example.com", password="Str0ngPass!123"
        )
        mod_group, _ = Group.objects.get_or_create(name="Модераторы")
        self.moderator.groups.add(mod_group)

        self.client.force_authenticate(user=self.user)
        self.course = Course.objects.create(
            title="Тестовый курс",
            description="Описание",
            owner=self.user,
        )
        # Урок создаётся сразу в setUp — доступен во всех тестах
        self.lesson = Lesson.objects.create(
            title="Тестовый урок",
            description="Описание урока",
            video_url="https://www.youtube.com/watch?v=abc",
            course=self.course,
            owner=self.user,
        )

    # --- CRUD курса ---

    def test_create_course(self):
        resp = self.client.post(
            "/materials/courses/",
            {"title": "Новый курс", "description": "Описание"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["owner"], self.user.id)

    def test_list_courses_own_only(self):
        Course.objects.create(title="Чужой", description="", owner=self.other)
        resp = self.client.get("/materials/courses/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 1)
        self.assertEqual(resp.data["results"][0]["id"], self.course.id)

    # --- CRUD урока + валидатор ---

    def test_create_lesson(self):
        resp = self.client.post(
            "/materials/lessons/",
            {
                "title": "Урок 1",
                "description": "Описание урока",
                "video_url": "https://www.youtube.com/watch?v=abc",
                "course": self.course.id,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["owner"], self.user.id)

    def test_retrieve_lesson(self):
        """GET /materials/lessons/<id>/ — отдельный тест получения урока."""
        resp = self.client.get(f"/materials/lessons/{self.lesson.id}/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["id"], self.lesson.id)
        self.assertEqual(resp.data["title"], "Тестовый урок")

    def test_create_lesson_invalid_video_url(self):
        resp = self.client.post(
            "/materials/lessons/",
            {
                "title": "Урок с левой ссылкой",
                "description": "",
                "video_url": "https://example.com/video",
                "course": self.course.id,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("youtube.com", str(resp.data).lower())

    def test_update_lesson(self):
        resp = self.client.patch(
            f"/materials/lessons/{self.lesson.id}/",
            {"title": "Новый урок"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, "Новый урок")

    def test_delete_lesson(self):
        resp = self.client.delete(f"/materials/lessons/{self.lesson.id}/")
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Lesson.objects.filter(id=self.lesson.id).exists())

    # --- счётчик уроков ---

    def test_lesson_count_in_course(self):
        resp = self.client.get(f"/materials/courses/{self.course.id}/")
        self.assertEqual(resp.data["lessons_count"], 1)
        self.assertEqual(len(resp.data["lessons"]), 1)

    def test_lessons_count_zero_for_empty_course(self):
        empty_course = Course.objects.create(
            title="Пустой курс", description="", owner=self.user
        )
        resp = self.client.get(f"/materials/courses/{empty_course.id}/")
        self.assertEqual(resp.data["lessons_count"], 0)
        self.assertEqual(resp.data["lessons"], [])

    def test_lessons_count_matches_multiple_lessons(self):
        for i in range(2):
            Lesson.objects.create(
                title=f"Доп. урок {i}", description="",
                course=self.course, owner=self.user
            )
        # В setUp уже есть один урок, плюс два новых = 3
        resp = self.client.get(f"/materials/courses/{self.course.id}/")
        self.assertEqual(resp.data["lessons_count"], 3)
        self.assertEqual(len(resp.data["lessons"]), 3)

    def test_lessons_count_is_serializer_method_field(self):
        field = CourseSerializer().fields["lessons_count"]
        self.assertIsInstance(field, SerializerMethodField)

    # --- подписка ---

    def test_subscription_add_and_remove(self):
        resp = self.client.post(
            "/materials/subscriptions/",
            {"course_id": self.course.id},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["message"], "подписка добавлена")
        self.assertTrue(
            Subscription.objects.filter(
                user=self.user, course=self.course
            ).exists()
        )

        resp = self.client.post(
            "/materials/subscriptions/",
            {"course_id": self.course.id},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["message"], "подписка удалена")
        self.assertFalse(
            Subscription.objects.filter(
                user=self.user, course=self.course
            ).exists()
        )

    def test_subscription_without_course_id_returns_400(self):
        resp = self.client.post(
            "/materials/subscriptions/",
            {},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_subscription_nonexistent_course_returns_404(self):
        resp = self.client.post(
            "/materials/subscriptions/",
            {"course_id": 999999},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_subscription_flag_in_course(self):
        resp = self.client.get(f"/materials/courses/{self.course.id}/")
        self.assertFalse(resp.data["is_subscribed"])

        self.client.post(
            "/materials/subscriptions/",
            {"course_id": self.course.id},
            format="json",
        )
        resp = self.client.get(f"/materials/courses/{self.course.id}/")
        self.assertTrue(resp.data["is_subscribed"])

    # --- права: чужие объекты ---

    def test_other_user_cannot_see_foreign_course(self):
        self.client.force_authenticate(user=self.other)
        resp = self.client.get(f"/materials/courses/{self.course.id}/")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_other_user_cannot_see_foreign_lesson(self):
        self.client.force_authenticate(user=self.other)
        resp = self.client.get(f"/materials/lessons/{self.lesson.id}/")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_other_user_cannot_update_foreign_course(self):
        self.client.force_authenticate(user=self.other)
        resp = self.client.patch(
            f"/materials/courses/{self.course.id}/",
            {"title": "Взлом"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_other_user_cannot_delete_foreign_course(self):
        self.client.force_authenticate(user=self.other)
        resp = self.client.delete(f"/materials/courses/{self.course.id}/")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    # --- права: модератор ---

    def test_moderator_sees_all_courses(self):
        Course.objects.create(title="Чужой", description="", owner=self.other)
        self.client.force_authenticate(user=self.moderator)
        resp = self.client.get("/materials/courses/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 2)

    def test_moderator_cannot_create_course(self):
        self.client.force_authenticate(user=self.moderator)
        resp = self.client.post(
            "/materials/courses/",
            {"title": "Модерский курс", "description": ""},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_moderator_can_update_course(self):
        self.client.force_authenticate(user=self.moderator)
        resp = self.client.patch(
            f"/materials/courses/{self.course.id}/",
            {"title": "Обновлённый"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_moderator_cannot_delete_course(self):
        self.client.force_authenticate(user=self.moderator)
        resp = self.client.delete(f"/materials/courses/{self.course.id}/")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_moderator_cannot_create_lesson(self):
        self.client.force_authenticate(user=self.moderator)
        resp = self.client.post(
            "/materials/lessons/",
            {"title": "Урок", "description": "", "course": self.course.id},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_moderator_cannot_delete_lesson(self):
        self.client.force_authenticate(user=self.moderator)
        resp = self.client.delete(f"/materials/lessons/{self.lesson.id}/")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    # --- авторизация ---

    def test_unauthorized_cannot_list_courses(self):
        self.client.force_authenticate(user=None)
        resp = self.client.get("/materials/courses/")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthorized_cannot_create_course(self):
        self.client.force_authenticate(user=None)
        resp = self.client.post(
            "/materials/courses/",
            {"title": "Анонимный курс", "description": ""},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- пагинация ---

    def test_courses_pagination(self):
        for i in range(4):
            Course.objects.create(
                title=f"Курс {i}", description="", owner=self.user
            )
        resp = self.client.get("/materials/courses/?page=1&page_size=2")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data["results"]), 2)
        self.assertIn("next", resp.data)