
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
    return (
        has_role(user, "Admin")
        or has_role(user, "Master Admin")
    )


def get_active_role(request):
    session = getattr(request, "session", {})
    active_role = session.get("marketplace_active_role")

    if active_role in ("client", "freelancer"):
        return active_role

    # Backward compatibility for existing single-role sessions.
    user = request.user
    is_client = has_role(user, "Client")
    is_freelancer = has_role(user, "Freelancer")

    if is_client and not is_freelancer:
        return "client"

    if is_freelancer and not is_client:
        return "freelancer"

    return None


class IsMarketplaceAuthenticated(BasePermission):
    """Authenticate against the project's users table and session."""

    def has_permission(self, request, view):
        return getattr(request.user, "user_id", None) is not None


class IsNotAdmin(BasePermission):
    message = "حساب‌های مدیر امکان انجام عملیات بازار کار را ندارند."

    def has_permission(self, request, view):
        return not is_admin_user(request.user)


class IsClient(BasePermission):
    message = "فقط کاربران کارفرما با نقش فعال کارفرما مجاز به انجام این عملیات هستند."

    def has_permission(self, request, view):
        return (
            has_role(request.user, "Client")
            and get_active_role(request) == "client"
        )


class IsFreelancer(BasePermission):
    message = "فقط کاربران فریلنسر با نقش فعال فریلنسر مجاز به انجام این عملیات هستند."

    def has_permission(self, request, view):
        return (
            has_role(request.user, "Freelancer")
            and get_active_role(request) == "freelancer"
        )
