from rest_framework.test import APITestCase
from rest_framework import status
from .models import Course, Lesson


class CourseLessonAPITest(APITestCase):

    def setUp(self):
        self.course = Course.objects.create(
            title="Тестовый курс",
            description="Описание"
        )

    def test_create_course(self):
        resp = self.client.post(
            "/materials/courses/",
            {"title": "Новый курс", "description": "Описание"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["title"], "Новый курс")

    def test_list_courses(self):
        resp = self.client.get("/materials/courses/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_create_lesson(self):
        resp = self.client.post(
            "/materials/lessons/",
            {
                "title": "Урок 1",
                "description": "Описание урока",
                "video_url": "https://youtube.com/watch?v=abc",
                "course": self.course.id,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["course"], self.course.id)

    def test_lesson_count_in_course(self):
        Lesson.objects.create(
            title="Урок 1",
            description="",
            course=self.course,
        )
        resp = self.client.get(f"/materials/courses/{self.course.id}/")
        self.assertEqual(resp.data["lessons_count"], 1)
        self.assertEqual(len(resp.data["lessons"]), 1)

    def test_delete_lesson(self):
        lesson = Lesson.objects.create(
            title="Урок 1",
            description="",
            course=self.course,
        )
        resp = self.client.delete(f"/materials/lessons/{lesson.id}/")
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Lesson.objects.filter(id=lesson.id).exists())