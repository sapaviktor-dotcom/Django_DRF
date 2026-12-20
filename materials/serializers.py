from rest_framework import serializers
from .models import Course, Lesson


# Сначала объявляем сериализатор для Урока
class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ['id', 'title', 'description', 'preview', 'video_url', 'course']


# Затем для Курса, и теперь мы можем использовать LessonSerializer
class CourseSerializer(serializers.ModelSerializer):
    lessons_count = serializers.SerializerMethodField()
    # Добавляем вложенный список уроков
    lessons = LessonSerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'title', 'preview', 'description', 'owner', 'lessons_count', 'lessons']

    def get_lessons_count(self, obj):
        return obj.lessons.count()