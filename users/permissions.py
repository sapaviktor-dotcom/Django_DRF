from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsModer(BasePermission):
    """Пользователь входит в группу 'Модераторы'."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.groups.filter(name='Модераторы').exists()
        )


class IsOwner(BasePermission):
    """Пользователь — владелец объекта (поле owner)."""

    def has_object_permission(self, request, view, obj):
        return getattr(obj, 'owner_id', None) == request.user.id


class IsOwnerOrModerator(BasePermission):
    """Читать — любой авторизованный; менять — владелец или модератор."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if request.user.groups.filter(name='Модераторы').exists():
            return True
        return getattr(obj, 'owner_id', None) == request.user.id


class IsNotModeratorOrOwner(BasePermission):
    """Удалять может только владелец, но не модератор."""

    def has_object_permission(self, request, view, obj):
        if request.user.groups.filter(name='Модераторы').exists():
            return False
        return getattr(obj, 'owner_id', None) == request.user.id

class IsSelf(BasePermission):
    """Пользователь может менять/удалять только свой профиль."""

    def has_object_permission(self, request, view, obj):
        return obj.id == request.user.id