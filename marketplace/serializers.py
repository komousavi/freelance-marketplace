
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
        required=False,
        error_messages={
            "invalid_choice": "وضعیت انتخاب‌شده معتبر نیست."
        }
    )

    pricing_type = serializers.ChoiceField(
        choices=Project.PricingType.choices,
        required=False,
        default=Project.PricingType.FIXED,
        error_messages={
            "invalid_choice": "نوع قیمت‌گذاری انتخاب‌شده معتبر نیست."
        }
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

        # وضعیت پروژه هنگام ویرایش قابل تغییر نیست.
        if self.instance is not None and "status" in attrs:
            raise serializers.ValidationError({
                "status": "وضعیت پروژه از طریق ویرایش اطلاعات پروژه قابل تغییر نیست."
            })

        # بودجه باید بزرگ‌تر از صفر باشد.
        for field in ("budget_min", "budget_max"):
            value = attrs.get(field)

            if value is not None and value <= 0:
                raise serializers.ValidationError({
                    field: "مبلغ بودجه باید بیشتر از صفر باشد."
                })

        # حداقل بودجه نباید از حداکثر بودجه بیشتر باشد.
        budget_min = attrs.get(
            "budget_min",
            getattr(self.instance, "budget_min", None)
        )

        budget_max = attrs.get(
            "budget_max",
            getattr(self.instance, "budget_max", None)
        )

        if (
            budget_min is not None
            and budget_max is not None
            and budget_min > budget_max
        ):
            raise serializers.ValidationError({
                "budget_max": "حداکثر بودجه نمی‌تواند کمتر از حداقل بودجه باشد."
            })

        # پروژه منتشرشده باید عنوان معتبر داشته باشد.
        if (
            self.instance is not None
            and self.instance.status == Project.Status.OPEN
        ):
            title = attrs.get("title", self.instance.title)

            if not title or not title.strip():
                raise serializers.ValidationError({
                    "title": "عنوان پروژه منتشرشده نمی‌تواند خالی باشد."
                })

            # پروژه منتشرشده باید حداقل یک دسته‌بندی داشته باشد.
            categories = attrs.get("categories")

            if categories is not None and len(categories) == 0:
                raise serializers.ValidationError({
                    "categories": "پروژه منتشرشده باید حداقل یک دسته‌بندی داشته باشد."
                })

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
            "project_id",
            "title",
            "description",
            "categories",
            "skills",
            "pricing_type",
            "budget_min",
            "budget_max",
            "deadline",
            "created_at",
            "updated_at",
            "status",
            "employer",
            "proposal_count",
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
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    proposed_hourly_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    cover_letter = serializers.CharField(
        required=False,
        allow_blank=True
    )

    estimated_days = serializers.IntegerField(min_value=1)

    def validate(self, attrs):
        project = self.context["project"]
        fixed_price = attrs.get("proposed_price")
        hourly_price = attrs.get("proposed_hourly_price")

        if project.pricing_type == Project.PricingType.FIXED:
            if fixed_price is None or fixed_price <= 0:
                raise serializers.ValidationError({
                    "proposed_price": "مبلغ پیشنهادی برای پروژه با قیمت ثابت باید بیشتر از صفر باشد."
                })

            if hourly_price is not None:
                raise serializers.ValidationError({
                    "proposed_hourly_price": "برای پروژه با قیمت ثابت، نرخ ساعتی ارسال نکنید."
                })

        else:
            if hourly_price is None or hourly_price <= 0:
                raise serializers.ValidationError({
                    "proposed_hourly_price": "نرخ ساعتی پیشنهادی باید بیشتر از صفر باشد."
                })

            if fixed_price is not None:
                raise serializers.ValidationError({
                    "proposed_price": "برای پروژه ساعتی، مبلغ ثابت ارسال نکنید."
                })

        return attrs


class ProposalListSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(
        source="project.title",
        read_only=True
    )

    project_id = serializers.IntegerField(
        source="project.project_id",
        read_only=True
    )

    class Meta:
        model = Proposal
        fields = [
            "proposal_id",
            "project_id",
            "project_title",
            "proposed_price",
            "proposed_hourly_price",
            "cover_letter",
            "estimated_days",
            "submitted_at",
            "status",
        ]


class ReceivedProposalSerializer(serializers.ModelSerializer):
    freelancer = serializers.SerializerMethodField()

    class Meta:
        model = Proposal
        fields = [
            "proposal_id",
            "freelancer",
            "proposed_price",
            "proposed_hourly_price",
            "cover_letter",
            "estimated_days",
            "submitted_at",
            "status",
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
    first_name = serializers.CharField(
        max_length=100,
        required=False,
    )
    last_name = serializers.CharField(
        max_length=100,
        required=False,
    )
    email = serializers.EmailField(
        max_length=255,
        required=False,
    )

    # اطلاعات پروفایل فریلنسر
    headline = serializers.CharField(
        max_length=200,
        required=False,
        allow_blank=True,
    )
    bio = serializers.CharField(
        required=False,
        allow_blank=True,
    )
    location = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
    )
    education = serializers.CharField(
        required=False,
        allow_blank=True,
    )
    certificates = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    skills = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        max_length=15,
    )

    skill_proficiencies = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        max_length=15,
    )

    # اطلاعات پروفایل کارفرما
    company_name = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
    )
    company_description = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    def validate(self, attrs):
        user = self.context["user"]
        active_role = self.context.get("active_role")

        freelancer_fields = {
            "headline",
            "bio",
            "location",
            "education",
            "certificates",
            "skills",
            "skill_proficiencies",
        }

        client_fields = {
            "company_name",
            "company_description",
        }

        if freelancer_fields.intersection(attrs):
            if active_role != "freelancer":
                raise serializers.ValidationError({
                    "detail": (
                        "برای ویرایش اطلاعات پروفایل فریلنسری، "
                        "باید نقش فعال شما فریلنسر باشد."
                    )
                })

            if not has_role(user, "Freelancer"):
                raise serializers.ValidationError({
                    "detail": "حساب شما نقش فریلنسر ندارد."
                })

        if client_fields.intersection(attrs):
            if active_role != "client":
                raise serializers.ValidationError({
                    "detail": (
                        "برای ویرایش اطلاعات شرکت، "
                        "باید نقش فعال شما کارفرما باشد."
                    )
                })

            if not has_role(user, "Client"):
                raise serializers.ValidationError({
                    "detail": "حساب شما نقش کارفرما ندارد."
                })

        # سطح مهارت بدون ارسال فهرست مهارت‌ها پذیرفته نمی‌شود.
        if "skill_proficiencies" in attrs and "skills" not in attrs:
            raise serializers.ValidationError({
                "skill_proficiencies": (
                    "برای تعیین سطح مهارت‌ها، "
                    "ارسال فهرست skills نیز الزامی است."
                )
            })

        if "skills" in attrs and "skill_proficiencies" in attrs:
            skill_ids = set(attrs["skills"])
            proficiency_ids = {
                item["skill_id"]
                for item in attrs["skill_proficiencies"]
                if "skill_id" in item
            }

            if skill_ids != proficiency_ids:
                raise serializers.ValidationError({
                    "skill_proficiencies": (
                        "شناسه مهارت‌ها در skills و "
                        "skill_proficiencies باید یکسان باشد."
                    )
                })

        return attrs

    def validate_email(self, value):
        user = self.context["user"]

        if User.objects.filter(
            email__iexact=value
        ).exclude(user_id=user.user_id).exists():
            raise serializers.ValidationError(
                "این ایمیل قبلاً در سامانه ثبت شده است."
            )

        return value.strip().lower()

    def validate_skills(self, values):
        if len(values) != len(set(values)):
            raise serializers.ValidationError(
                "انتخاب مهارت تکراری مجاز نیست."
            )

        found = set(
            Skill.objects.filter(
                skill_id__in=values
            ).values_list("skill_id", flat=True)
        )

        if found != set(values):
            raise serializers.ValidationError(
                "یک یا چند مهارت انتخاب‌شده در سامانه وجود ندارند."
            )

        return values

    def validate_skill_proficiencies(self, values):
        allowed_levels = {
            choice[0]
            for choice in FreelancerSkill.Proficiency.choices
        }

        seen_skill_ids = set()

        for item in values:
            if set(item.keys()) != {
                "skill_id",
                "proficiency_level",
            }:
                raise serializers.ValidationError(
                    "هر سطح مهارت باید شامل skill_id و proficiency_level باشد."
                )

            skill_id = item["skill_id"]

            if (
                not isinstance(skill_id, int)
                or isinstance(skill_id, bool)
                or skill_id < 1
            ):
                raise serializers.ValidationError(
                    "شناسه مهارت باید یک عدد صحیح مثبت باشد."
                )

            if skill_id in seen_skill_ids:
                raise serializers.ValidationError(
                    "برای یک مهارت نمی‌توان چند سطح متفاوت ارسال کرد."
                )

            seen_skill_ids.add(skill_id)

            if item["proficiency_level"] not in allowed_levels:
                raise serializers.ValidationError(
                    "سطح مهارت ارسال‌شده معتبر نیست."
                )

        found = set(
            Skill.objects.filter(
                skill_id__in=seen_skill_ids
            ).values_list("skill_id", flat=True)
        )

        if found != seen_skill_ids:
            raise serializers.ValidationError(
                "یک یا چند مهارت انتخاب‌شده در سامانه وجود ندارند."
            )

        return values
