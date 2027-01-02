from urllib.parse import urlparse

from django.core.exceptions import ValidationError


ALLOWED_HOSTS = ("youtube.com", "www.youtube.com", "m.youtube.com")


def validate_youtube_url(value):
    """Разрешает только ссылки, ведущие на youtube.com """
    if not value:
        return

    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()

    if host not in ALLOWED_HOSTS:
        raise ValidationError(
            "Ссылка должна вести только на youtube.com. "
            f"Получен домен: {host or 'не указан'}."
        )

    if parsed.scheme not in ("http", "https"):
        raise ValidationError(
            "Ссылка должна начинаться с http:// или https://."
        )