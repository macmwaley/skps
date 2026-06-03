from rest_framework.permissions import BasePermission


class IsAdministrator(BasePermission):
    """Default project permission: authenticated administrators only."""
    message = "Administrator access is required."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and getattr(user, "is_administrator", False))
