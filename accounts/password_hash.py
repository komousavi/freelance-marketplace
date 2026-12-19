
import bcrypt


def hash_password(user_password: str) -> str:
    """
    Hash a password using bcrypt.
    Convert the bcrypt prefix from $2b$ to $2a$
    for compatibility with PostgreSQL pgcrypto.
    """

    if not isinstance(user_password, str):
        raise ValueError("رمز عبور باید به‌صورت متن وارد شود.")

    password_bytes = user_password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError(
            "طول رمز عبور نباید بیشتر از ۷۲ بایت باشد."
        )

    hashed_password = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt(rounds=12)
    ).decode("ascii")

    if hashed_password.startswith("$2b$"):
        hashed_password = "$2a$" + hashed_password[4:]

    return hashed_password


def verify_password(
    user_password: str,
    saved_password_hash: str
) -> bool:
    """
    Verify a password against a previously stored bcrypt hash.
    """

    if not isinstance(user_password, str):
        return False

    if not isinstance(saved_password_hash, str):
        return False

    try:
        password_bytes = user_password.encode("utf-8")

        if len(password_bytes) > 72:
            return False

        hash_bytes = saved_password_hash.encode("ascii")

        return bcrypt.checkpw(password_bytes, hash_bytes)

    except (ValueError, TypeError, UnicodeEncodeError):
        return False
