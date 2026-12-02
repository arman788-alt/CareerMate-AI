from rest_framework.permissions import BasePermission

from apps.accounts.models import User


class RolePermission(BasePermission):
    """Base permission for endpoints restricted to one account role."""

    allowed_role = None

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.role == self.allowed_role
        )


class IsStudent(RolePermission):
    allowed_role = User.Role.STUDENT


class IsRecruiter(RolePermission):
    allowed_role = User.Role.RECRUITER


class IsAdministrator(RolePermission):
    allowed_role = User.Role.ADMINISTRATOR
