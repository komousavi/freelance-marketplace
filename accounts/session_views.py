
import hashlib
import secrets

from django.conf import settings
from accounts.validators import validate_password_value
from django.core.cache import cache
from django.core.mail import send_mail
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from django.db import transaction
from django.utils import timezone

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from accounts.authentication import MarketplaceSessionAuthentication
from accounts.models import User, UserRole
from accounts.permissions import IsMarketplaceAuthenticated
from accounts.password_hash import hash_password, verify_password


RATE_LIMIT = 5
RATE_WINDOW_SECONDS = 300
RESET_TOKEN_SECONDS = 900


def _rate_limit_key(operation, identity):
    normalized_identity = identity.strip().lower()
    identity_hash = hashlib.sha256(
        normalized_identity.encode("utf-8")
    ).hexdigest()
    return f"{operation}:{identity_hash}"


def _is_rate_limited(key):
    attempts_key = f"{key}:attempts"
    lock_key = f"{key}:lock"

    if cache.get(lock_key):
        return True

    if cache.add(attempts_key, 1, timeout=RATE_WINDOW_SECONDS):
        attempts = 1
    else:
        try:
            attempts = cache.incr(attempts_key)
        except ValueError:
            cache.set(attempts_key, 1, timeout=RATE_WINDOW_SECONDS)
            attempts = 1

    if attempts >= RATE_LIMIT:
        cache.set(lock_key, True, timeout=RATE_WINDOW_SECONDS)
        cache.delete(attempts_key)
        return True

    return False


def _clear_rate_limit(key):
    cache.delete(f"{key}:attempts")
    cache.delete(f"{key}:lock")


def _user_roles(user):
    return list(
        UserRole.objects.filter(user_id=user.user_id)
        .select_related("role")
        .values_list("role__role_name", flat=True)
    )


def _password_version(user):
    return hashlib.sha256(
        user.password_hash.encode("utf-8")
    ).hexdigest()


class CsrfTokenView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "csrfToken": get_token(request._request)
        })


@method_decorator(csrf_protect, name="dispatch")
class SessionLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")

        if (
            not isinstance(username, str)
            or not username.strip()
            or not isinstance(password, str)
            or not password
        ):
            return Response(
                {"detail": "Username and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        username = username.strip()
        rate_key = _rate_limit_key("login", username)

        if cache.get(f"{rate_key}:lock"):
            return self.too_many_requests()

        user = User.objects.filter(
            username__iexact=username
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
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        _clear_rate_limit(rate_key)

        request.session.flush()
        request.session["marketplace_user_id"] = user.user_id
        request.session["marketplace_password_version"] = (
            _password_version(user)
        )
        request.session.cycle_key()

        return Response(
            {
                "detail": "Login successful.",
                "user": {
                    "user_id": user.user_id,
                    "username": user.username,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "roles": _user_roles(user),
                },
            },
            status=status.HTTP_200_OK,
        )

    @staticmethod
    def too_many_requests():
        return Response(
            {"detail": "Too many requests. Try again in 5 minutes."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )


class SessionLogoutView(APIView):
    authentication_classes = [MarketplaceSessionAuthentication]
    permission_classes = [IsMarketplaceAuthenticated]

    def post(self, request):
        request._request.session.flush()

        return Response({
            "detail": "Logged out successfully."
        })


class ForgotPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")

        if not isinstance(email, str) or not email.strip():
            return Response(
                {"email": "A valid email is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = email.strip().lower()
        rate_key = _rate_limit_key("forgot-password", email)

        if _is_rate_limited(rate_key):
            return SessionLoginView.too_many_requests()

        user = User.objects.filter(
            email__iexact=email
        ).first()

        if user is not None and user.account_status == "Active":
            token = secrets.token_urlsafe(32)

            token_hash = hashlib.sha256(
                token.encode("utf-8")
            ).hexdigest()

            cache.set(
                f"password-reset:{token_hash}",
                user.user_id,
                timeout=RESET_TOKEN_SECONDS,
            )

            reset_url = request.build_absolute_uri(
                f"/accounts/reset-password/?token={token}"
            )

            send_mail(
                subject="Freelance Marketplace password reset",
                message=(
                    "Use this one-time link within 15 minutes to reset "
                    f"your password:\n{reset_url}"
                ),
                from_email=getattr(
                    settings,
                    "DEFAULT_FROM_EMAIL",
                    None,
                ),
                recipient_list=[user.email],
                fail_silently=False,
            )

        return Response(
            {
                "detail": (
                    "If the email is registered, "
                    "a reset link has been sent."
                )
            },
            status=status.HTTP_200_OK,
        )


class ResetPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("token")
        password = request.data.get("password")
        confirm_password = request.data.get("confirm_password")

        if not all(
            isinstance(value, str) and value
            for value in (token, password, confirm_password)
        ):
            return Response(
                {
                    "detail": (
                        "Token, password and confirmation are required."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if password != confirm_password:
            return Response(
                {"confirm_password": "Passwords do not match."},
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

        token_key = f"password-reset:{token_hash}"
        used_key = f"{token_key}:used"

        user_id = cache.get(token_key)

        if user_id is None:
            return Response(
                {
                    "token": (
                        "This reset link is invalid, expired "
                        "or already used."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Claim the token to prevent simultaneous reuse.
        if not cache.add(
            used_key,
            True,
            timeout=RESET_TOKEN_SECONDS,
        ):
            return Response(
                {"token": "This reset link has already been used."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            with transaction.atomic():
                user = User.objects.select_for_update().get(
                    user_id=user_id
                )

                user.password_hash = hash_password(password)
                user.last_updated_at = timezone.now()

                user.save(
                    update_fields=[
                        "password_hash",
                        "last_updated_at",
                    ]
                )

        except User.DoesNotExist:
            cache.delete(token_key)
            cache.delete(used_key)

            return Response(
                {
                    "token": (
                        "This reset link is invalid, expired "
                        "or already used."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception:
            # If the database operation fails, allow retrying the link.
            cache.delete(used_key)
            raise

        cache.delete(token_key)
        cache.delete(used_key)

        return Response(
            {"detail": "Password reset successful."},
            status=status.HTTP_200_OK,
        )
