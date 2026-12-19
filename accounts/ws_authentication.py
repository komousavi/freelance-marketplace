
import hashlib
import hmac

from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser

from accounts.models import User


@database_sync_to_async
def get_authenticated_user(session):

    user_id = session.get("marketplace_user_id")

    if user_id is None:
        return None

    try:
        user = User.objects.get(
            user_id=user_id,
            account_status="Active",
        )

    except User.DoesNotExist:
        return None

    stored_password_version = session.get(
        "marketplace_password_version"
    )

    current_password_version = hashlib.sha256(
        user.password_hash.encode("utf-8")
    ).hexdigest()

    password_version_matches = (
        stored_password_version is not None
        and hmac.compare_digest(
            stored_password_version,
            current_password_version,
        )
    )

    if not password_version_matches:
        return None

    return user


class MarketplaceWebSocketAuthMiddleware:

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):

        session = scope.get("session")

        if session is None:
            scope["user"] = AnonymousUser()
        else:
            user = await get_authenticated_user(session)
            scope["user"] = user or AnonymousUser()

        return await self.inner(scope, receive, send)
