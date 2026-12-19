
import hashlib
import logging
import secrets

from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import connection, transaction
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import MarketplaceSessionAuthentication
from accounts.models import (
    ClientProfile,
    FreelancerProfile,
    Role,
    User,
    UserRole,
)
from accounts.password_hash import hash_password, verify_password
from accounts.permissions import IsMarketplaceAuthenticated
from accounts.validators import validate_password_value


logger = logging.getLogger(__name__)


RATE_LIMIT = 5
RATE_WINDOW_SECONDS = 300

FORGOT_PASSWORD_IP_RATE_LIMIT = 20

RESET_TOKEN_SECONDS = 900
RESET_LOCK_SECONDS = 60


# --------------------------------------------------
# Cache and security helpers
# --------------------------------------------------

def _rate_limit_key(operation, identity):
    normalized_identity = str(identity).strip().lower()

    identity_hash = hashlib.sha256(
        normalized_identity.encode("utf-8")
    ).hexdigest()

    return f"{operation}:{identity_hash}"


def _is_rate_limited(key, limit=RATE_LIMIT):
    attempts_key = f"{key}:attempts"
    lock_key = f"{key}:lock"

    if cache.get(lock_key):
        return True

    if cache.add(
        attempts_key,
        1,
        timeout=RATE_WINDOW_SECONDS,
    ):
        attempts = 1
    else:
        try:
            attempts = cache.incr(attempts_key)
        except ValueError:
            cache.set(
                attempts_key,
                1,
                timeout=RATE_WINDOW_SECONDS,
            )
            attempts = 1

    if attempts >= limit:
        cache.set(
            lock_key,
            True,
            timeout=RATE_WINDOW_SECONDS,
        )
        cache.delete(attempts_key)
        return True
    return False


def _clear_rate_limit(key):
    cache.delete(f"{key}:attempts")
    cache.delete(f"{key}:lock")


def _request_ip(request):
    # REMOTE_ADDR is used instead of trusting arbitrary
    # X-Forwarded-For headers.
    return request.META.get("REMOTE_ADDR", "unknown")


def _user_roles(user):
    return list(
        UserRole.objects.filter(
            user_id=user.user_id
        )
        .select_related("role")
        .values_list("role__role_name", flat=True)
    )


def _password_version(user):
    return hashlib.sha256(
        user.password_hash.encode("utf-8")
    ).hexdigest()


def _reset_token_key(token_hash):
    return f"password-reset:{token_hash}"


def _reset_user_token_key(user_id):
    return f"password-reset-user:{user_id}"


def _reset_user_lock_key(user_id):
    return f"password-reset-user-lock:{user_id}"


def _invalidate_user_reset_token(user_id):
    """
    Invalidate the currently registered reset token
    belonging to this user.
    """

    user_token_key = _reset_user_token_key(user_id)

    previous_token_hash = cache.get(user_token_key)

    if previous_token_hash:
        previous_token_key = _reset_token_key(
            previous_token_hash
        )

        cache.delete(previous_token_key)
        cache.delete(f"{previous_token_key}:used")

    cache.delete(user_token_key)


def _invalid_reset_token_response():
    return Response(
        {
            "token": (
                "لینک بازیابی رمز عبور نامعتبر است، "
                "منقضی شده یا قبلاً استفاده شده است."
            )
        },
        status=status.HTTP_400_BAD_REQUEST,
    )


# --------------------------------------------------
# CSRF
# --------------------------------------------------

class CsrfTokenView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "csrfToken": get_token(request._request)
        })


# --------------------------------------------------
# Login
# --------------------------------------------------

@method_decorator(csrf_protect, name="dispatch")
class SessionLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")

        if (
            not isinstance(email, str)
            or not email.strip()
            or not isinstance(password, str)
            or not password
        ):
            return Response(
                {"detail": "Email and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        role_was_provided = "role" in request.data
        requested_role = request.data.get("role")

        if role_was_provided:
            if not isinstance(requested_role, str):
                return Response(
                    {"detail": "Role must be client or freelancer."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            requested_role = requested_role.strip().lower()

            if requested_role not in ("client", "freelancer"):
                return Response(
                    {"detail": "Role must be client or freelancer."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        email = email.strip().lower()

        rate_key = _rate_limit_key("login", email)

        if cache.get(f"{rate_key}:lock"):
            return self.too_many_requests()

        user = User.objects.filter(
            email__iexact=email
        ).first()

        valid_login = (
            user is not None
            and user.account_status == "Active"
            and verify_password(password, user.password_hash)
        )

        if not valid_login:
            if _is_rate_limited(rate_key):
                return self.too_many_requests()

            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        active_role = None

        with transaction.atomic():
            locked_user = User.objects.select_for_update().filter(
                user_id=user.user_id
            ).first()

            if locked_user is None:
                return Response(
                    {"detail": "User account was not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            roles = _user_roles(locked_user)
            normalized_roles = {name.strip().lower() for name in roles}

            is_admin = (
                "admin" in normalized_roles
                or "master admin" in normalized_roles
            )

            marketplace_roles = normalized_roles.intersection(
                {"client", "freelancer"}
            )

            if role_was_provided:
                if is_admin:
                    return Response(
                        {"detail": "Admin accounts cannot switch marketplace roles."},
                        status=status.HTTP_403_FORBIDDEN,
                    )

                role_name = (
                    "Client" if requested_role == "client" else "Freelancer"
                )

                role_object = Role.objects.filter(
                    role_name__iexact=role_name
                ).first()

                if role_object is None:
                    return Response(
                        {"detail": "Requested role is not configured."},
                        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    )

                if requested_role not in marketplace_roles:
                    with connection.cursor() as cursor:
                        cursor.execute(
                            """
                            INSERT INTO user_roles (user_id, role_id)
                            VALUES (%s, %s)
                            """,
                            [locked_user.user_id, role_object.role_id],
                        )

                if requested_role == "client":
                    ClientProfile.objects.get_or_create(
                        user_id=locked_user.user_id
                    )
                else:
                    FreelancerProfile.objects.get_or_create(
                        user_id=locked_user.user_id
                    )

                active_role = requested_role

            else:
                if len(marketplace_roles) > 1:
                    return Response(
                        {
                            "detail": (
                                "This account has multiple marketplace roles. "
                                "Please specify the role."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if not is_admin and len(marketplace_roles) == 1:
                    active_role = next(iter(marketplace_roles))

        _clear_rate_limit(rate_key)

        request.session.flush()

        request.session["marketplace_user_id"] = locked_user.user_id
        request.session["marketplace_password_version"] = (
            _password_version(locked_user)
        )

        if active_role is not None:
            request.session["marketplace_active_role"] = active_role

        request.session.cycle_key()

        return Response(
            {
                "detail": "Login successful.",
                "user": {
                    "user_id": locked_user.user_id,
                    "username": locked_user.username,
                    "email": locked_user.email,
                    "first_name": locked_user.first_name,
                    "last_name": locked_user.last_name,
                    "roles": _user_roles(locked_user),
                    "active_role": active_role,
                },
            },
            status=status.HTTP_200_OK,
        )


    @staticmethod
    def too_many_requests():
        return Response(
            {
                "detail": (
                    "تعداد درخواست‌های شما بیش از حد مجاز است. "
                    "لطفاً ۵ دقیقه دیگر دوباره تلاش کنید."
                )
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )


# --------------------------------------------------
# Logout
# --------------------------------------------------

class SessionLogoutView(APIView):
    authentication_classes = [
        MarketplaceSessionAuthentication
    ]

    permission_classes = [
        IsMarketplaceAuthenticated
    ]

    def post(self, request):
        request._request.session.flush()

        return Response({
            "detail": "خروج از حساب کاربری با موفقیت انجام شد."
        })


# --------------------------------------------------
# Forgot Password
# --------------------------------------------------

class ForgotPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")

        if (
            not isinstance(email, str)
            or not email.strip()
        ):
            return Response(
                {
                    "email": "لطفاً یک ایمیل معتبر وارد کنید."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = email.strip().lower()

        # Rate limit by email.
        email_rate_key = _rate_limit_key(
            "forgot-password",
            email,
        )

        if _is_rate_limited(email_rate_key):
            return SessionLoginView.too_many_requests()

        # Rate limit by IP.
        ip_rate_key = _rate_limit_key(
            "forgot-password-ip",
            _request_ip(request),
        )

        if _is_rate_limited(
            ip_rate_key,
            limit=FORGOT_PASSWORD_IP_RATE_LIMIT,
        ):
            return SessionLoginView.too_many_requests()

        user = User.objects.filter(
            email__iexact=email
        ).first()

        if (
            user is not None
            and user.account_status == "Active"
        ):
            user_id = user.user_id

            user_lock_key = _reset_user_lock_key(
                user_id
            )

            # Prevent concurrent token issuance/reset
            # operations for the same user.
            if cache.add(
                user_lock_key,
                True,
                timeout=RESET_LOCK_SECONDS,
            ):
                token = secrets.token_urlsafe(32)

                token_hash = hashlib.sha256(
                    token.encode("utf-8")
                ).hexdigest()

                token_key = _reset_token_key(
                    token_hash
                )

                try:
                    # A newly issued token invalidates
                    # the previous token for this user.
                    _invalidate_user_reset_token(
                        user_id
                    )

                    cache.set(
                        token_key,
                        user_id,
                        timeout=RESET_TOKEN_SECONDS,
                    )

                    cache.set(
                        _reset_user_token_key(user_id),
                        token_hash,
                        timeout=RESET_TOKEN_SECONDS,
                    )

                finally:
                    cache.delete(user_lock_key)

                frontend_reset_url = getattr(
                    settings,
                    "PASSWORD_RESET_FRONTEND_URL",
                    "http://localhost:5000/reset-password",
                ).rstrip("/")
                reset_url = f"{frontend_reset_url}?token={token}"

                try:
                    send_mail(
                        subject=(
                            "بازیابی رمز عبور - بازار کار فریلنسری"
                        ),
                        message=(
                            "برای تغییر رمز عبور خود، حداکثر تا "
                            "۱۵ دقیقه آینده از لینک زیر استفاده کنید:\n"
                            f"{reset_url}\n\n"
                            "اگر شما درخواست بازیابی رمز عبور نداده‌اید، "
                            "این ایمیل را نادیده بگیرید."
                        ),
                        from_email=getattr(
                            settings,
                            "DEFAULT_FROM_EMAIL",
                            None,
                        ),
                        recipient_list=[user.email],
                        fail_silently=False,
                    )

                except Exception:
                    # Do not expose email delivery errors
                    # or account information to the client.
                    logger.exception(
                        "ارسال ایمیل بازیابی رمز عبور ناموفق بود."
                    )

                    # Invalidate the token if email delivery failed.
                    if (
                        cache.get(
                            _reset_user_token_key(user_id)
                        )
                        == token_hash
                    ):
                        cache.delete(token_key)

                        cache.delete(
                            _reset_user_token_key(user_id)
                        )

        # Same response for registered, unregistered
        # and inactive accounts.
        return Response(
            {
                "detail": (
                    "در صورت ثبت بودن این ایمیل در سامانه، "
                    "لینک بازیابی رمز عبور برای شما ارسال خواهد شد."
                )
            },
            status=status.HTTP_200_OK,
        )


# --------------------------------------------------
# Reset Password
# --------------------------------------------------

class ResetPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("token")
        password = request.data.get("password")
        confirm_password = request.data.get(
            "confirm_password"
        )

        if not all(
            isinstance(value, str) and value
            for value in (
                token,
                password,
                confirm_password,
            )
        ):
            return Response(
                {
                    "detail": (
                        "توکن، رمز عبور و تکرار رمز عبور الزامی هستند."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if password != confirm_password:
            return Response(
                {
                    "confirm_password": (
                        "رمز عبور و تکرار آن مطابقت ندارند."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password_value(password)

        except Exception as error:
            return Response(
                {
                    "password": getattr(
                        error,
                        "messages",
                        [str(error)],
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        token_hash = hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

        token_key = _reset_token_key(
            token_hash
        )

        used_key = f"{token_key}:used"

        user_id = cache.get(token_key)

        if user_id is None:
            return _invalid_reset_token_response()

        user_token_key = _reset_user_token_key(
            user_id
        )

        user_lock_key = _reset_user_lock_key(
            user_id
        )

        if not cache.add(
            user_lock_key,
            True,
            timeout=RESET_LOCK_SECONDS,
        ):
            return _invalid_reset_token_response()

        try:
            current_token_hash = cache.get(
                user_token_key
            )

            current_user_id = cache.get(
                token_key
            )

            if (
                current_token_hash != token_hash
                or current_user_id != user_id
            ):
                return _invalid_reset_token_response()

            if not cache.add(
                used_key,
                True,
                timeout=RESET_TOKEN_SECONDS,
            ):
                return Response(
                    {
                        "token": (
                            "این لینک بازیابی قبلاً استفاده شده است."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                with transaction.atomic():
                    user = User.objects.select_for_update().get(
                        user_id=user_id
                    )

                    user.password_hash = hash_password(
                        password
                    )

                    user.last_updated_at = timezone.now()

                    user.save(
                        update_fields=[
                            "password_hash",
                            "last_updated_at",
                        ]
                    )

            except User.DoesNotExist:
                _invalidate_user_reset_token(
                    user_id
                )

                return _invalid_reset_token_response()

            except Exception:
                cache.delete(used_key)
                raise

            _invalidate_user_reset_token(
                user_id
            )

            return Response(
                {
                    "detail": (
                        "رمز عبور شما با موفقیت تغییر کرد."
                    )
                },
                status=status.HTTP_200_OK,
            )

        finally:
            cache.delete(user_lock_key)
