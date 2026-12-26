from rest_framework import serializers

from marketplace.models import PortfolioItem


class PortfolioItemSerializer(serializers.ModelSerializer):

    freelancer_id = serializers.IntegerField(
        source="freelancer.freelancer_id",
        read_only=True,
    )

    class Meta:
        model = PortfolioItem

        fields = [
            "portfolio_id",
            "freelancer_id",
            "title",
            "description",
            "project_url",
            "image_url",
            "created_at",
        ]

        read_only_fields = [
            "portfolio_id",
            "freelancer_id",
            "created_at",
        ]

    def validate_title(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "عنوان نمونه‌کار نمی‌تواند خالی باشد."
            )

        if len(value) > 200:
            raise serializers.ValidationError(
                "عنوان نمونه‌کار نباید بیشتر از ۲۰۰ کاراکتر باشد."
            )

        return value

    def validate_project_url(self, value):
        if value:
            value = value.strip()

            if not value:
                return None

            serializer = serializers.URLField()
            return serializer.run_validation(value)

        return value

    def validate_image_url(self, value):
        if value:
            value = value.strip()

            if not value:
                return None

            serializer = serializers.URLField()
            return serializer.run_validation(value)

        return value