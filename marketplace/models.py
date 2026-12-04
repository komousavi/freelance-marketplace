
from django.db import models

from accounts.models import ClientProfile, FreelancerProfile


class Skill(models.Model):
    skill_id = models.AutoField(primary_key=True)
    skill_name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "skills"
        managed = False
        ordering = ["skill_name"]

    def __str__(self):
        return self.skill_name


class Category(models.Model):
    category_id = models.AutoField(primary_key=True)
    category_name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "categories"
        managed = False
        ordering = ["category_name"]

    def __str__(self):
        return self.category_name


class Project(models.Model):
    class Status(models.TextChoices):
        DRAFT = "Draft", "Draft"
        OPEN = "Open", "Open"
        IN_PROGRESS = "In Progress", "In Progress"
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
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    budget_max = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    status = models.CharField(max_length=20, choices=Status.choices)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField(null=True, blank=True)
    deadline = models.DateField(null=True, blank=True)
    pricing_type = models.CharField(max_length=20, choices=PricingType.choices)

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


class ProjectCategory(models.Model):
    pk = models.CompositePrimaryKey("project_id", "category_id")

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


class ProjectSkill(models.Model):
    pk = models.CompositePrimaryKey("project_id", "skill_id")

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


class FreelancerSkill(models.Model):
    class Proficiency(models.TextChoices):
        BEGINNER = "Beginner", "Beginner"
        INTERMEDIATE = "Intermediate", "Intermediate"
        ADVANCED = "Advanced", "Advanced"

    pk = models.CompositePrimaryKey("freelancer_id", "skill_id")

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

    cover_letter = models.TextField(null=True, blank=True)
    proposed_price = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    proposed_hourly_price = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    status = models.CharField(max_length=20, choices=Status.choices)
    estimated_days = models.PositiveIntegerField(null=True, blank=True)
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
