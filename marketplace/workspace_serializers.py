
from rest_framework import serializers

from marketplace.models import Message, Submission, Review


# =========================
# Messages
# =========================

class MessageCreateSerializer(serializers.Serializer):
    message_text = serializers.CharField(
        trim_whitespace=True,
        allow_blank=False
    )


class MessageReadSerializer(serializers.ModelSerializer):
    project_id = serializers.IntegerField(read_only=True)

    sender_user_id = serializers.IntegerField(
        source="sender.user_id",
        read_only=True
    )

    sender_username = serializers.CharField(
        source="sender.username",
        read_only=True
    )

    class Meta:
        model = Message
        fields = [
            "message_id",
            "project_id",
            "sender_user_id",
            "sender_username",
            "message_text",
            "sent_at",
            "read_at",
        ]
        read_only_fields = fields


# =========================
# Submissions
# =========================

class SubmissionCreateSerializer(serializers.Serializer):
    title = serializers.CharField(
        max_length=200,
        trim_whitespace=True
    )

    description = serializers.CharField(
        trim_whitespace=True
    )

    file_url = serializers.URLField(
        required=False,
        allow_null=True
    )

    external_link = serializers.URLField(
        required=False,
        allow_null=True
    )

    def validate(self, attrs):
        if not attrs.get("file_url") and not attrs.get("external_link"):
            raise serializers.ValidationError({
                "file_url": (
                    "At least one file URL or external link is required."
                )
            })

        return attrs


class SubmissionReadSerializer(serializers.ModelSerializer):
    project_id = serializers.IntegerField(read_only=True)

    submitted_by_user_id = serializers.IntegerField(
        source="submitted_by.user.user_id",
        read_only=True
    )

    reviewed_by_user_id = serializers.IntegerField(
        source="reviewed_by.user_id",
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = Submission
        fields = [
            "submission_id",
            "project_id",
            "version_number",
            "title",
            "description",
            "file_url",
            "external_link",
            "status",
            "submitted_at",
            "submitted_by_user_id",
            "reviewed_by_user_id",
            "reviewed_at",
            "review_feedback",
        ]
        read_only_fields = fields


class SubmissionDecisionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=["approve", "request_revision"]
    )

    feedback = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True
    )

    def validate(self, attrs):
        if (
            attrs["action"] == "request_revision"
            and not attrs.get("feedback", "").strip()
        ):
            raise serializers.ValidationError({
                "feedback": (
                    "Feedback is required when requesting a revision."
                )
            })

        return attrs


# =========================
# Reviews
# =========================

class ReviewCreateSerializer(serializers.Serializer):
    rating = serializers.IntegerField(
        min_value=1,
        max_value=5
    )

    comment = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True
    )


class ReviewReadSerializer(serializers.ModelSerializer):
    project_id = serializers.IntegerField(read_only=True)

    reviewer_user_id = serializers.IntegerField(
        source="reviewer.user_id",
        read_only=True
    )

    reviewee_user_id = serializers.IntegerField(
        source="reviewee.user_id",
        read_only=True
    )

    reviewer_username = serializers.CharField(
        source="reviewer.username",
        read_only=True
    )

    reviewee_username = serializers.CharField(
        source="reviewee.username",
        read_only=True
    )

    class Meta:
        model = Review
        fields = [
            "review_id",
            "project_id",
            "reviewer_user_id",
            "reviewer_username",
            "reviewee_user_id",
            "reviewee_username",
            "rating",
            "comment",
            "created_at",
        ]
        read_only_fields = fields
