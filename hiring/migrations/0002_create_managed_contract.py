from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("hiring", "0001_initial"),
    ]

    operations = [

        # حذف مدل قدیمی از وضعیت Migration.
        # چون مدل قبلی managed=False بود، جدول فیزیکی حذف نمی‌شود.
        migrations.DeleteModel(
            name="Contract",
        ),

        # ایجاد مدل قرارداد جدید با جدول مستقل و مدیریت‌شده.
        migrations.CreateModel(
            name="Contract",
            fields=[
                (
                    "contract_id",
                    models.BigAutoField(
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                (
                    "pricing_type",
                    models.CharField(
                        choices=[
                            ("Fixed", "Fixed"),
                            ("Hourly", "Hourly"),
                        ],
                        max_length=10,
                    ),
                ),
                (
                    "price",
                    models.DecimalField(
                        max_digits=12,
                        decimal_places=2,
                    ),
                ),
                (
                    "start_date",
                    models.DateField(),
                ),
                (
                    "end_date",
                    models.DateField(
                        blank=True,
                        null=True,
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("Active", "فعال"),
                            ("Completed", "تکمیل‌شده"),
                            ("Cancelled", "لغوشده"),
                        ],
                        default="Active",
                        max_length=20,
                    ),
                ),
                (
                    "contract_terms",
                    models.TextField(),
                ),
                (
                    "description",
                    models.TextField(
                        blank=True,
                        null=True,
                    ),
                ),
                (
                    "client_signed_at",
                    models.DateTimeField(
                        blank=True,
                        null=True,
                    ),
                ),
                (
                    "freelancer_signed_at",
                    models.DateTimeField(
                        blank=True,
                        null=True,
                    ),
                ),
                (
                    "created_at",
                    models.DateTimeField(
                        auto_now_add=True,
                    ),
                ),
                (
                    "offer",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="contract",
                        to="hiring.offer",
                    ),
                ),
                (
                    "project",
                    models.OneToOneField(
                        db_column="project_id",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="contract",
                        to="marketplace.project",
                    ),
                ),
                (
                    "proposal",
                    models.OneToOneField(
                        db_column="proposal_id",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="contract",
                        to="marketplace.proposal",
                    ),
                ),
            ],
            options={
                "db_table": "hiring_contracts",
                "ordering": ["-start_date"],
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(("price__gt", 0)),
                        name="hiring_contract_price_positive",
                    ),
                ],
            },
        ),
    ]