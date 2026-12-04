from django.db import transaction
from rest_framework import serializers

from accounts.models import User
from accounts.permissions import has_role
from marketplace.models import (
    Category,
    FreelancerSkill,
    Project,
    Proposal,
    Skill,
)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["category_id", "category_name"]


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["skill_id", "skill_name"]



class ProjectWriteSerializer(serializers.ModelSerializer):
    categories = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Category.objects.all(),
        required=False
    )

    skills = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Skill.objects.all(),
        required=False
    )

    status = serializers.ChoiceField(
        choices=[Project.Status.DRAFT],
        required=False
    )

    title = serializers.CharField(
        max_length=200,
        required=False,
        allow_blank=True,
        default=""
    )

    description = serializers.CharField(
        required=False,
        allow_blank=True,
        default=""
    )

    pricing_type = serializers.ChoiceField(
        choices=Project.PricingType.choices,
        required=False,
        default=Project.PricingType.FIXED
    )

    budget_min = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    budget_max = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    class Meta:
        model = Project
        fields = [
            "title",
            "description",
            "pricing_type",
            "budget_min",
            "budget_max",
            "deadline",
            "categories",
            "skills",
            "status",
        ]

    def validate(self, attrs):
        instance = self.instance

        # Status can only be set during creation as Draft.
        # It cannot be changed through project update.
        if instance is not None and "status" in self.initial_data:
            raise serializers.ValidationError({
                "status": "Use the publish endpoint to change project status."
            })

        budget_min = attrs.get(
            "budget_min",
            getattr(instance, "budget_min", None)
        )

        budget_max = attrs.get(
            "budget_max",
            getattr(instance, "budget_max", None)
        )

        pricing_type = attrs.get(
            "pricing_type",
            getattr(instance, "pricing_type", Project.PricingType.FIXED)
        )

        for field_name, amount in (
            ("budget_min", budget_min),
            ("budget_max", budget_max),
        ):
            if amount is not None and amount <= 0:
                raise serializers.ValidationError({
                    field_name: "Amount must be greater than zero."
                })

        if (
            budget_min is not None
            and budget_max is not None
            and budget_min > budget_max
        ):
            raise serializers.ValidationError({
                "budget_max": "Maximum budget cannot be lower than minimum budget."
            })

        status_value = attrs.get(
            "status",
            getattr(instance, "status", Project.Status.DRAFT)
        )

        if instance is None and status_value != Project.Status.DRAFT:
            raise serializers.ValidationError({
                "status": (
                    "Projects must be created as Draft. "
                    "Use the publish endpoint to publish."
                )
            })

        # An Open project must remain complete after every update.
        if instance is not None and instance.status == Project.Status.OPEN:
            title = attrs.get("title", instance.title)
            description = attrs.get("description", instance.description)

            categories = attrs.get("categories")
            if categories is None:
                has_categories = instance.categories.exists()
            else:
                has_categories = len(categories) > 0

            skills = attrs.get("skills")
            if skills is None:
                has_skills = instance.skills.exists()
            else:
                has_skills = len(skills) > 0

            errors = {}

            if not title or not title.strip():
                errors["title"] = "Title is required for an Open project."

            if not description or not description.strip():
                errors["description"] = (
                    "Description is required for an Open project."
                )

            if not has_categories:
                errors["categories"] = (
                    "An Open project must have at least one category."
                )

            if not has_skills:
                errors["skills"] = (
                    "An Open project must have at least one required skill."
                )

            if pricing_type == Project.PricingType.FIXED:
                if budget_min is None or budget_max is None:
                    errors["budget"] = (
                        "Fixed-price projects require minimum and maximum budgets."
                    )

            elif pricing_type == Project.PricingType.HOURLY:
                if budget_min is None:
                    errors["budget_min"] = (
                        "An hourly project requires an hourly rate."
                    )

            if errors:
                raise serializers.ValidationError(errors)

        return attrs

    def create(self, validated_data):
        categories = validated_data.pop("categories", [])
        skills = validated_data.pop("skills", [])

        project = Project.objects.create(**validated_data)

        if categories:
            project.categories.set(categories)

        if skills:
            project.skills.set(skills)

        return project

    @transaction.atomic
    def update(self, instance, validated_data):
        categories = validated_data.pop("categories", None)
        skills = validated_data.pop("skills", None)

        for field, value in validated_data.items():
            setattr(instance, field, value)

        instance.save()

        if categories is not None:
            instance.categories.set(categories)

        if skills is not None:
            instance.skills.set(skills)

        return instance

class ProjectReadSerializer(serializers.ModelSerializer):
    categories = CategorySerializer(many=True, read_only=True)
    skills = SkillSerializer(many=True, read_only=True)
    employer = serializers.SerializerMethodField()
    proposal_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Project
        fields = [
            "project_id", "title", "description", "categories", "skills",
            "pricing_type", "budget_min", "budget_max", "deadline",
            "created_at", "updated_at", "status", "employer", "proposal_count",
        ]

    def get_employer(self, project):
        user = project.client.user
        return {
            "user_id": user.user_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
        }


class ProposalCreateSerializer(serializers.Serializer):
    proposed_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    proposed_hourly_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    cover_letter = serializers.CharField(required=False, allow_blank=True)
    estimated_days = serializers.IntegerField(min_value=1)

    def validate(self, attrs):
        project = self.context["project"]
        fixed_price = attrs.get("proposed_price")
        hourly_price = attrs.get("proposed_hourly_price")

        if project.pricing_type == Project.PricingType.FIXED:
            if fixed_price is None or fixed_price <= 0:
                raise serializers.ValidationError({"proposed_price": "A positive fixed-price proposal is required."})
            if hourly_price is not None:
                raise serializers.ValidationError({"proposed_hourly_price": "Do not send an hourly rate for a fixed-price project."})
        else:
            if hourly_price is None or hourly_price <= 0:
                raise serializers.ValidationError({"proposed_hourly_price": "A positive hourly rate is required."})
            if fixed_price is not None:
                raise serializers.ValidationError({"proposed_price": "Do not send a fixed price for an hourly project."})

        return attrs


class ProposalListSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(source="project.title", read_only=True)
    project_id = serializers.IntegerField(source="project.project_id", read_only=True)

    class Meta:
        model = Proposal
        fields = [
            "proposal_id", "project_id", "project_title", "proposed_price",
            "proposed_hourly_price", "cover_letter", "estimated_days",
            "submitted_at", "status",
        ]


class ReceivedProposalSerializer(serializers.ModelSerializer):
    freelancer = serializers.SerializerMethodField()

    class Meta:
        model = Proposal
        fields = [
            "proposal_id", "freelancer", "proposed_price", "proposed_hourly_price",
            "cover_letter", "estimated_days", "submitted_at", "status",
        ]

    def get_freelancer(self, proposal):
        profile = proposal.freelancer
        user = profile.user
        skill_names = list(
            Skill.objects.filter(
                freelancerskill__freelancer_id=profile.freelancer_id
            ).values_list("skill_name", flat=True)
        )
        return {
            "user_id": user.user_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "headline": profile.headline,
            "bio": profile.bio,
            "skills": skill_names,
        }


class ProfileUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=100, required=False)
    last_name = serializers.CharField(max_length=100, required=False)
    email = serializers.EmailField(max_length=255, required=False)
    headline = serializers.CharField(max_length=200, required=False, allow_blank=True)
    bio = serializers.CharField(required=False, allow_blank=True)
    skills = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        max_length=15,
    )
    company_name = serializers.CharField(
        max_length=100, required=False, allow_blank=True
    )
    company_description = serializers.CharField(
        required=False, allow_blank=True
    )

    def validate(self, attrs):
        user = self.context["user"]
        freelancer_fields = {"headline", "bio", "skills"}
        client_fields = {"company_name", "company_description"}

        if freelancer_fields.intersection(attrs) and not has_role(user, "Freelancer"):
            raise serializers.ValidationError(
                {"detail": "Only Freelancer accounts can update freelancer profile fields."}
            )

        if client_fields.intersection(attrs) and not has_role(user, "Client"):
            raise serializers.ValidationError(
                {"detail": "Only Client accounts can update company profile fields."}
            )

        return attrs

    def validate_email(self, value):
        user = self.context["user"]
        if User.objects.filter(email__iexact=value).exclude(user_id=user.user_id).exists():
            raise serializers.ValidationError("This email is already registered.")
        return value.strip().lower()

    def validate_skills(self, values):
        if len(values) != len(set(values)):
            raise serializers.ValidationError("Duplicate skills are not allowed.")
        found = set(Skill.objects.filter(skill_id__in=values).values_list("skill_id", flat=True))
        if found != set(values):
            raise serializers.ValidationError("One or more selected skills do not exist.")
        return values
