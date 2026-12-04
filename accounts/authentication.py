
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
                "Your session is no longer valid."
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
                "Your session is no longer valid."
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
                    f"CSRF Failed: {reason}"
                )

        return user, None
