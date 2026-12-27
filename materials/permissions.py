from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsModer(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.groups.filter(name='Модераторы').exists()
        )


class IsOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return getattr(obj, 'owner_id', None) == request.user.id


class IsOwnerOrModerator(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if request.user.groups.filter(name='Модераторы').exists():
            return True
        return getattr(obj, 'owner_id', None) == request.user.id


class IsNotModeratorOrOwner(BasePermission):
    """Удалять может только владелец; модератору запрещено."""

    def has_object_permission(self, request, view, obj):
        if request.user.groups.filter(name='Модераторы').exists():
            return False
        return getattr(obj, 'owner_id', None) == request.user.id


class NotModer(BasePermission):
    """Пользователь НЕ входит в группу 'Модераторы'."""

    def has_permission(self, request, view):
        return not (
            request.user
            and request.user.is_authenticated
            and request.user.groups.filter(name='Модераторы').exists()
        )