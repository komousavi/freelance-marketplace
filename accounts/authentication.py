
import hashlib
import hmac

from django.middleware.csrf import CsrfViewMiddleware

from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied

from accounts.models import User


class MarketplaceSessionAuthentication(BaseAuthentication):
    """Authenticate a user from the Django session."""

    def authenticate(self, request):
        django_request = request._request
        session = django_request.session

        user_id = session.get("marketplace_user_id")

        if user_id is None:
            return None

        try:
            user = User.objects.get(
                user_id=user_id,
                account_status="Active",
            )
        except User.DoesNotExist:
            session.flush()
            raise AuthenticationFailed(
                "نشست کاربری شما معتبر نیست. لطفاً دوباره وارد شوید."
            )

        stored_password_version = session.get(
            "marketplace_password_version"
        )

        current_password_version = hashlib.sha256(
            user.password_hash.encode("utf-8")
        ).hexdigest()

        if (
            not stored_password_version
            or not hmac.compare_digest(
                stored_password_version,
                current_password_version,
            )
        ):
            session.flush()
            raise AuthenticationFailed(
                "نشست کاربری شما معتبر نیست. لطفاً دوباره وارد شوید."
            )

        if django_request.method not in (
            "GET",
            "HEAD",
            "OPTIONS",
            "TRACE",
        ):
            check = CsrfViewMiddleware(lambda req: None)
            check.process_request(django_request)

            reason = check.process_view(
                django_request,
                None,
                (),
                {},
            )

            if reason:
                raise PermissionDenied(
                    "اعتبارسنجی امنیتی درخواست ناموفق بود. لطفاً صفحه را تازه‌سازی کرده و دوباره تلاش کنید."
                )

        return user, None
