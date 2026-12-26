from decimal import Decimal

from rest_framework import serializers

from accounts.models import FreelancerProfile

from hiring.models import (
    ShortlistEntry,
    ProposalMessage,
    Offer,
    Contract,
    ContractVersion,
    ContractChangeRequest,
)


class ShortlistCreateSerializer(serializers.Serializer):
    freelancer_id = serializers.IntegerField(min_value=1)

    def validate_freelancer_id(self, value):
        if not FreelancerProfile.objects.filter(
            freelancer_id=value
        ).exists():
            raise serializers.ValidationError(
                "فریلنسر موردنظر پیدا نشد."
            )
        return value


class ShortlistReadSerializer(serializers.ModelSerializer):
    freelancer_id = serializers.IntegerField(
        source="freelancer.freelancer_id",
        read_only=True,
    )
    user_id = serializers.IntegerField(
        source="freelancer.user.user_id",
        read_only=True,
    )
    username = serializers.CharField(
        source="freelancer.user.username",
        read_only=True,
    )
    first_name = serializers.CharField(
        source="freelancer.user.first_name",
        read_only=True,
    )
    last_name = serializers.CharField(
        source="freelancer.user.last_name",
        read_only=True,
    )
    headline = serializers.CharField(
        source="freelancer.headline",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = ShortlistEntry
        fields = [
            "shortlist_id",
            "freelancer_id",
            "user_id",
            "username",
            "first_name",
            "last_name",
            "headline",
            "added_at",
        ]
        read_only_fields = fields


class ProposalMessageCreateSerializer(serializers.Serializer):
    message_text = serializers.CharField(
        max_length=10000,
        trim_whitespace=True,
        allow_blank=False,
    )


class ProposalMessageReadSerializer(serializers.ModelSerializer):
    sender_user_id = serializers.IntegerField(
        source="sender.user_id",
        read_only=True,
    )
    sender_username = serializers.CharField(
        source="sender.username",
        read_only=True,
    )

    class Meta:
        model = ProposalMessage
        fields = [
            "message_id",
            "sender_user_id",
            "sender_username",
            "message_text",
            "sent_at",
            "read_at",
        ]
        read_only_fields = fields


class OfferCreateSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    estimated_days = serializers.IntegerField(
        min_value=1,
        max_value=3650,
    )
    contract_terms = serializers.CharField(
        trim_whitespace=True,
        allow_blank=False,
        max_length=10000,
    )


class ContractVersionReadSerializer(serializers.ModelSerializer):
    created_by_user_id = serializers.IntegerField(
        source="created_by.user_id",
        read_only=True,
    )

    class Meta:
        model = ContractVersion
        fields = [
            "version_id",
            "version_number",
            "pricing_type",
            "amount",
            "estimated_days",
            "contract_terms",
            "created_by_user_id",
            "created_at",
            "client_signed_at",
            "freelancer_signed_at",
            "is_current",
        ]
        read_only_fields = fields


class ContractChangeRequestCreateSerializer(serializers.Serializer):
    requested_changes = serializers.CharField(
        max_length=10000,
        trim_whitespace=True,
        allow_blank=False,
    )


class ContractChangeRequestDecisionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=("accept", "reject"))
    revised_contract_terms = serializers.CharField(
        max_length=10000,
        trim_whitespace=True,
        allow_blank=False,
        required=False,
    )
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        required=False,
    )
    estimated_days = serializers.IntegerField(
        min_value=1,
        max_value=3650,
        required=False,
    )
    response_note = serializers.CharField(
        max_length=5000,
        trim_whitespace=True,
        allow_blank=True,
        required=False,
    )

    def validate(self, attrs):
        if attrs["action"] == "accept" and not any(
            key in attrs
            for key in (
                "revised_contract_terms",
                "amount",
                "estimated_days",
            )
        ):
            raise serializers.ValidationError(
                "برای پذیرش درخواست اصلاح، حداقل یکی از شرایط اصلاح‌شده قرارداد را ارسال کنید."
            )
        return attrs


class OfferDecisionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=("accept", "reject"))


class ContractChangeRequestReadSerializer(serializers.ModelSerializer):
    based_on_version_number = serializers.IntegerField(
        source="based_on_version.version_number",
        read_only=True,
    )
    requested_by_user_id = serializers.IntegerField(
        source="requested_by.user_id",
        read_only=True,
    )
    responded_by_user_id = serializers.IntegerField(
        source="responded_by.user_id",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = ContractChangeRequest
        fields = [
            "request_id",
            "offer_id",
            "based_on_version_number",
            "requested_by_user_id",
            "requested_changes",
            "status",
            "response_note",
            "responded_by_user_id",
            "requested_at",
            "responded_at",
        ]
        read_only_fields = fields


class OfferReadSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(
        source="project.title",
        read_only=True,
    )
    client_username = serializers.CharField(
        source="client.username",
        read_only=True,
    )
    freelancer_username = serializers.CharField(
        source="freelancer.username",
        read_only=True,
    )
    contract_versions = ContractVersionReadSerializer(
        many=True,
        read_only=True,
    )
    change_requests = ContractChangeRequestReadSerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = Offer
        fields = [
            "offer_id",
            "proposal_id",
            "project_id",
            "project_title",
            "client_username",
            "freelancer_username",
            "pricing_type",
            "amount",
            "estimated_days",
            "contract_terms",
            "status",
            "created_at",
            "responded_at",
            "contract_versions",
            "change_requests",
        ]
        read_only_fields = fields


class ContractReadSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(
        source="project.title",
        read_only=True,
    )
    proposal_id = serializers.IntegerField(read_only=True)
    offer_id = serializers.IntegerField(read_only=True)
    version_id = serializers.IntegerField(
        source="version.version_id",
        read_only=True,
        allow_null=True,
    )
    version_number = serializers.IntegerField(
        source="version.version_number",
        read_only=True,
        allow_null=True,
    )
    freelancer_username = serializers.CharField(
        source="proposal.freelancer.user.username",
        read_only=True,
    )
    client_username = serializers.CharField(
        source="project.client.user.username",
        read_only=True,
    )

    class Meta:
        model = Contract
        fields = [
            "contract_id",
            "project_id",
            "project_title",
            "proposal_id",
            "offer_id",
            "version_id",
            "version_number",
            "client_username",
            "freelancer_username",
            "pricing_type",
            "price",
            "start_date",
            "end_date",
            "status",
            "contract_terms",
            "description",
            "client_signed_at",
            "freelancer_signed_at",
            "created_at",
        ]
        read_only_fields = fields
