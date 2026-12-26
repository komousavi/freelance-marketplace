from django.db import models
from django.db.models import Q

from accounts.models import User, FreelancerProfile
from marketplace.models import Project, Proposal


class ShortlistEntry(models.Model):
    shortlist_id = models.BigAutoField(primary_key=True)

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="shortlist_entries",
    )
    freelancer = models.ForeignKey(
        FreelancerProfile,
        on_delete=models.CASCADE,
        related_name="shortlisted_entries",
    )
    added_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="shortlist_entries",
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "hiring_shortlist"
        constraints = [
            models.UniqueConstraint(
                fields=["project", "freelancer"],
                name="unique_project_shortlisted_freelancer",
            )
        ]
        ordering = ["-added_at"]


class ProposalConversation(models.Model):
    conversation_id = models.BigAutoField(primary_key=True)

    proposal = models.OneToOneField(
        Proposal,
        on_delete=models.CASCADE,
        related_name="conversation",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "proposal_conversations"


class ProposalMessage(models.Model):
    message_id = models.BigAutoField(primary_key=True)

    conversation = models.ForeignKey(
        ProposalConversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="proposal_messages",
    )
    message_text = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "proposal_messages"
        ordering = ["sent_at"]


class Offer(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pending", "در انتظار پاسخ"
        ACCEPTED = "Accepted", "پذیرفته‌شده"
        REJECTED = "Rejected", "ردشده"
        EXPIRED = "Expired", "منقضی‌شده"

    class PricingType(models.TextChoices):
        FIXED = "Fixed", "قیمت ثابت"
        HOURLY = "Hourly", "ساعتی"

    offer_id = models.BigAutoField(primary_key=True)

    proposal = models.ForeignKey(
        Proposal,
        on_delete=models.PROTECT,
        related_name="offers",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.PROTECT,
        related_name="offers",
    )
    client = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="sent_offers",
    )
    freelancer = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="received_offers",
    )
    pricing_type = models.CharField(
        max_length=10,
        choices=PricingType.choices,
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    estimated_days = models.PositiveIntegerField()
    contract_terms = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "hiring_offers"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="offer_amount_positive",
            ),
            models.CheckConstraint(
                condition=Q(estimated_days__gt=0),
                name="offer_estimated_days_positive",
            ),
            models.UniqueConstraint(
                fields=["proposal"],
                condition=Q(status="Pending"),
                name="one_pending_offer_per_proposal",
            ),
        ]


class ContractVersion(models.Model):
    version_id = models.BigAutoField(primary_key=True)

    offer = models.ForeignKey(
        Offer,
        on_delete=models.CASCADE,
        related_name="contract_versions",
    )
    version_number = models.PositiveIntegerField()
    pricing_type = models.CharField(
        max_length=10,
        choices=Offer.PricingType.choices,
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    estimated_days = models.PositiveIntegerField()
    contract_terms = models.TextField()

    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="created_contract_versions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    # در نسخه اولیه، امضای کلاینت به‌واسطه ایجاد Offer و تأیید شرایط آن
    # ضمنی است. در نسخه اصلاح‌شده، امضای کلاینت هنگام پذیرش اصلاح ثبت می‌شود.
    client_signed_at = models.DateTimeField(null=True, blank=True)
    freelancer_signed_at = models.DateTimeField(null=True, blank=True)

    is_current = models.BooleanField(default=True)

    source_request = models.ForeignKey(
        "ContractChangeRequest",
        on_delete=models.SET_NULL,
        related_name="created_versions",
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "hiring_contract_versions"
        ordering = ["offer_id", "version_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["offer", "version_number"],
                name="unique_offer_contract_version",
            ),
            models.UniqueConstraint(
                fields=["offer"],
                condition=Q(is_current=True),
                name="one_current_contract_version_per_offer",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="contract_version_amount_positive",
            ),
            models.CheckConstraint(
                condition=Q(estimated_days__gt=0),
                name="contract_version_days_positive",
            ),
        ]


class ContractChangeRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pending", "در انتظار بررسی"
        ACCEPTED = "Accepted", "پذیرفته‌شده"
        REJECTED = "Rejected", "ردشده"
        CANCELLED = "Cancelled", "لغوشده"

    request_id = models.BigAutoField(primary_key=True)

    offer = models.ForeignKey(
        Offer,
        on_delete=models.CASCADE,
        related_name="change_requests",
    )
    based_on_version = models.ForeignKey(
        ContractVersion,
        on_delete=models.PROTECT,
        related_name="change_requests",
    )
    requested_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="contract_change_requests",
    )
    requested_changes = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    response_note = models.TextField(blank=True, null=True)
    responded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="responded_contract_change_requests",
        null=True,
        blank=True,
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "hiring_contract_change_requests"
        ordering = ["-requested_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["offer"],
                condition=Q(status="Pending"),
                name="one_pending_change_request_per_offer",
            )
        ]


class Contract(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "Active", "فعال"
        COMPLETED = "Completed", "تکمیل‌شده"
        CANCELLED = "Cancelled", "لغوشده"

    contract_id = models.BigAutoField(primary_key=True)

    project = models.OneToOneField(
        Project,
        on_delete=models.PROTECT,
        db_column="project_id",
        related_name="contract",
    )
    proposal = models.OneToOneField(
        Proposal,
        on_delete=models.PROTECT,
        db_column="proposal_id",
        related_name="contract",
    )
    offer = models.OneToOneField(
        Offer,
        on_delete=models.PROTECT,
        db_column="offer_id",
        related_name="contract",
    )
    version = models.ForeignKey(
        ContractVersion,
        on_delete=models.PROTECT,
        related_name="contracts",
        null=True,
        blank=True,
    )

    pricing_type = models.CharField(
        max_length=10,
        choices=Offer.PricingType.choices,
    )
    price = models.DecimalField(max_digits=12, decimal_places=2)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    contract_terms = models.TextField()
    description = models.TextField(blank=True, null=True)
    client_signed_at = models.DateTimeField(null=True, blank=True)
    freelancer_signed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "hiring_contracts"
        ordering = ["-start_date"]
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gt=0),
                name="hiring_contract_price_positive",
            ),
        ]
