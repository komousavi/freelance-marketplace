
from rest_framework import serializers

from accounts.validators import (
    validate_username,
    validate_role,
    validate_password_value,
)


class RegisterSerializer(serializers.Serializer):

    first_name = serializers.CharField(
        max_length=100,
        trim_whitespace=True
    )

    last_name = serializers.CharField(
        max_length=100,
        trim_whitespace=True
    )

    username = serializers.CharField(
        max_length=50,
        trim_whitespace=True,
        validators=[validate_username]
    )

    email = serializers.EmailField(
        max_length=255,
        trim_whitespace=True
    )

    phonenumber = serializers.CharField(
        max_length=20,
        trim_whitespace=True,
        required=False,
        allow_blank=True,
        default="",
    )

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        validators=[validate_password_value]
    )

    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    role = serializers.CharField(
        trim_whitespace=True,
        validators=[validate_role]
    )

    def validate(self, attrs):

        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "رمز عبور و تکرار آن مطابقت ندارند."
            })

        attrs["username"] = attrs["username"].strip().lower()
        attrs["email"] = attrs["email"].strip().lower()
        attrs["phonenumber"] = attrs.get("phonenumber", "").strip()
        attrs["first_name"] = attrs["first_name"].strip()
        attrs["last_name"] = attrs["last_name"].strip()
        attrs["role"] = attrs["role"].strip().lower()

        return attrs