
from django.db import models
from django.db.models import Q

from accounts.models import FreelancerProfile

from accounts.models import (
    User,
    ClientProfile,
    FreelancerProfile,
)


# =====================================================
# SKILL
# =====================================================

class Skill(models.Model):
    skill_id = models.AutoField(primary_key=True)
    skill_name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "skills"
        managed = False
        ordering = ["skill_name"]

    def __str__(self):
        return self.skill_name


# =====================================================
# CATEGORY
# =====================================================

class Category(models.Model):
    category_id = models.AutoField(primary_key=True)
    category_name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "categories"
        managed = False
        ordering = ["category_name"]

    def __str__(self):
        return self.category_name


# =====================================================
# PROJECT
# =====================================================

class Project(models.Model):

    class Status(models.TextChoices):
        DRAFT = "Draft", "Draft"
        OPEN = "Open", "Open"
        IN_PROGRESS = "In Progress", "In Progress"
        SUBMITTED = "Submitted", "Submitted"
        REVISION_REQUESTED = "Revision Requested", "Revision Requested"
        COMPLETED = "Completed", "Completed"
        CANCELLED = "Cancelled", "Cancelled"

    class PricingType(models.TextChoices):
        FIXED = "Fixed", "Fixed Price"
        HOURLY = "Hourly", "Hourly"

    project_id = models.AutoField(primary_key=True)

    client = models.ForeignKey(
        ClientProfile,
        on_delete=models.DO_NOTHING,
        db_column="client_id",
        related_name="projects",
    )

    title = models.CharField(max_length=200)
    description = models.TextField()

    budget_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    budget_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
    )

    created_at = models.DateTimeField()
    updated_at = models.DateTimeField(null=True, blank=True)
    deadline = models.DateField(null=True, blank=True)

    pricing_type = models.CharField(
        max_length=20,
        choices=PricingType.choices,
    )

    categories = models.ManyToManyField(
        Category,
        through="ProjectCategory",
        related_name="projects",
    )

    skills = models.ManyToManyField(
        Skill,
        through="ProjectSkill",
        related_name="projects",
    )

    class Meta:
        db_table = "projects"
        managed = False
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


# =====================================================
# PROJECT CATEGORY
# =====================================================

class ProjectCategory(models.Model):

    pk = models.CompositePrimaryKey(
        "project_id",
        "category_id",
    )

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        db_column="project_id",
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        db_column="category_id",
    )

    class Meta:
        db_table = "project_categories"
        managed = False


# =====================================================
# PROJECT SKILL
# =====================================================

class ProjectSkill(models.Model):

    pk = models.CompositePrimaryKey(
        "project_id",
        "skill_id",
    )

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        db_column="project_id",
    )

    skill = models.ForeignKey(
        Skill,
        on_delete=models.DO_NOTHING,
        db_column="skill_id",
    )

    class Meta:
        db_table = "project_skill"
        managed = False


# =====================================================
# FREELANCER SKILL
# =====================================================

class FreelancerSkill(models.Model):

    class Proficiency(models.TextChoices):
        BEGINNER = "Beginner", "Beginner"
        INTERMEDIATE = "Intermediate", "Intermediate"
        ADVANCED = "Advanced", "Advanced"

    pk = models.CompositePrimaryKey(
        "freelancer_id",
        "skill_id",
    )

    freelancer = models.ForeignKey(
        FreelancerProfile,
        on_delete=models.CASCADE,
        db_column="freelancer_id",
        related_name="skill_links",
    )

    skill = models.ForeignKey(
        Skill,
        on_delete=models.DO_NOTHING,
        db_column="skill_id",
    )

    proficiency_level = models.CharField(
        max_length=20,
        choices=Proficiency.choices,
    )

    class Meta:
        db_table = "freelancer_skill"
        managed = False


# =====================================================
# PROPOSAL
# =====================================================

class Proposal(models.Model):

    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        ACCEPTED = "Accepted", "Accepted"
        REJECTED = "Rejected", "Rejected"
        WITHDRAWN = "Withdrawn", "Withdrawn"

    proposal_id = models.AutoField(primary_key=True)

    project = models.ForeignKey(
        Project,
        on_delete=models.DO_NOTHING,
        db_column="project_id",
        related_name="proposals",
    )

    freelancer = models.ForeignKey(
        FreelancerProfile,
        on_delete=models.DO_NOTHING,
        db_column="freelancer_id",
        related_name="proposals",
    )

    cover_letter = models.TextField(
        null=True,
        blank=True,
    )

    proposed_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    proposed_hourly_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
    )

    estimated_days = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    submitted_at = models.DateTimeField()

    class Meta:
        db_table = "proposals"
        managed = False
        ordering = ["-submitted_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["project", "freelancer"],
                name="unique_project_freelancer",
            ),
        ]

    def __str__(self):
        return f"Proposal {self.proposal_id} - {self.status}"


# =====================================================
# MESSAGE
# =====================================================

class Message(models.Model):

    message_id = models.AutoField(primary_key=True)

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        db_column="project_id",
        related_name="messages",
    )

    sender = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        db_column="sender_user_id",
        related_name="sent_messages",
    )

    message_text = models.TextField()

    sent_at = models.DateTimeField(
        auto_now_add=True,
    )

    read_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "messages"
        ordering = ["sent_at"]

    def __str__(self):
        return f"Message {self.message_id}"


# =====================================================
# SUBMISSION
# =====================================================


# =====================================================
# SUBMISSION
# =====================================================

class Submission(models.Model):

    class Status(models.TextChoices):
        SUBMITTED = "Submitted", "Submitted"
        REVISION_REQUESTED = (
            "Revision Requested",
            "Revision Requested",
        )
        APPROVED = "Approved", "Approved"

    submission_id = models.AutoField(primary_key=True)

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        db_column="project_id",
        related_name="submissions",
    )

    submitted_by = models.ForeignKey(
        FreelancerProfile,
        on_delete=models.PROTECT,
        db_column="submitted_by_freelancer_id",
        related_name="submissions",
    )

    version_number = models.PositiveIntegerField()

    title = models.CharField(max_length=200)

    description = models.TextField()

    uploaded_file = models.FileField(
        upload_to="submissions/%Y/%m/",
        null=True,
        blank=True,
    )

    file_url = models.TextField(
        null=True,
        blank=True,
    )

    external_link = models.TextField(
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.SUBMITTED,
    )

    submitted_at = models.DateTimeField(
        auto_now_add=True,
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        db_column="reviewed_by_user_id",
        related_name="reviewed_submissions",
        null=True,
        blank=True,
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    review_feedback = models.TextField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "submissions"
        ordering = ["project", "version_number"]

        constraints = [
            models.UniqueConstraint(
                fields=["project", "version_number"],
                name="unique_project_submission_version",
            ),

            models.UniqueConstraint(
                fields=["project"],
                condition=Q(status="Approved"),
                name="one_approved_submission_per_project",
            ),

            models.CheckConstraint(
                condition=(
                    (
                        Q(uploaded_file__isnull=False)
                        & ~Q(uploaded_file="")
                    )
                    |
                    (
                        Q(file_url__isnull=False)
                        & ~Q(file_url="")
                    )
                    |
                    (
                        Q(external_link__isnull=False)
                        & ~Q(external_link="")
                    )
                ),
                name="submission_must_have_file_or_link",
            ),
        ]

    def __str__(self):
        return (
            f"Submission {self.submission_id} "
            f"- Version {self.version_number}"
        )


# =====================================================
# REVIEW
# =====================================================

class Review(models.Model):

    review_id = models.AutoField(primary_key=True)

    rating = models.PositiveSmallIntegerField()

    comment = models.TextField(blank=True)

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        db_column="project_id",
        related_name="reviews",
    )

    reviewee = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        db_column="reviewee_user_id",
        related_name="received_reviews",
    )

    reviewer = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        db_column="reviewer_user_id",
        related_name="written_reviews",
    )

    class Meta:
        db_table = "reviews"
        ordering = ["-created_at"]

        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=1, rating__lte=5),
                name="review_rating_between_1_and_5",
            ),

            models.CheckConstraint(
                condition=~Q(reviewer= models.F("reviewee")),
                name="reviewer_cannot_review_self",
            ),

            models.UniqueConstraint(
                fields=["project", "reviewer"],
                name="unique_project_reviewer",
            ),
        ]

    def __str__(self):
        return f"Review {self.review_id} - Rating {self.rating}"


class PortfolioItem(models.Model):
    portfolio_id = models.AutoField(
        primary_key=True,
        db_column="portfolio_id",
    )

    freelancer = models.ForeignKey(
        FreelancerProfile,
        on_delete=models.CASCADE,
        db_column="freelancer_id",
        related_name="portfolio_items",
    )

    title = models.CharField(max_length=200)

    description = models.TextField(
        null=True,
        blank=True,
    )

    project_url = models.TextField(
        null=True,
        blank=True,
    )

    image_url = models.TextField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        managed = False
        db_table = "portfolio_item"
        ordering = ["-created_at", "-portfolio_id"]

    def __str__(self):
        return self.title