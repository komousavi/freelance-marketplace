from rest_framework.permissions import BasePermission

from accounts.models import UserRole


def has_role(user, role_name):
    user_id = getattr(user, "user_id", None)
    if user_id is None:
        return False

    return UserRole.objects.filter(
        user_id=user_id,
        role__role_name__iexact=role_name,
    ).exists()


def is_admin_user(user):
    return has_role(user, "Admin")


class IsMarketplaceAuthenticated(BasePermission):
    """Authenticate against the project's users table and session."""

    def has_permission(self, request, view):
        return getattr(request.user, "user_id", None) is not None


class IsNotAdmin(BasePermission):
    message = "Admin accounts cannot perform marketplace operations."

    def has_permission(self, request, view):
        return not is_admin_user(request.user)


class IsClient(BasePermission):
    message = "Only Client accounts can perform this operation."

    def has_permission(self, request, view):
        return has_role(request.user, "Client")


class IsFreelancer(BasePermission):
    message = "Only Freelancer accounts can perform this operation."

    def has_permission(self, request, view):
        return has_role(request.user, "Freelancer")
