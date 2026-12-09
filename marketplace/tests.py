from types import SimpleNamespace

from django.test import SimpleTestCase
from rest_framework import serializers

from marketplace.models import Project
from marketplace.serializers import ProjectWriteSerializer, ProposalCreateSerializer


class ProjectWriteSerializerTests(SimpleTestCase):
    def test_draft_can_be_incomplete(self):
        serializer = ProjectWriteSerializer(data={"status": Project.Status.DRAFT})
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_zero_budget_is_rejected(self):
        serializer = ProjectWriteSerializer(data={
            "status": Project.Status.DRAFT,
            "pricing_type": Project.PricingType.FIXED,
            "budget_min": "0",
            "budget_max": "100",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("budget_min", serializer.errors)

    def test_minimum_budget_cannot_exceed_maximum(self):
        serializer = ProjectWriteSerializer(data={
            "status": Project.Status.DRAFT,
            "pricing_type": Project.PricingType.FIXED,
            "budget_min": "200",
            "budget_max": "100",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("budget_max", serializer.errors)


class ProposalCreateSerializerTests(SimpleTestCase):
    def test_fixed_price_project_requires_positive_fixed_price(self):
        project = SimpleNamespace(pricing_type=Project.PricingType.FIXED)
        serializer = ProposalCreateSerializer(
            data={"proposed_price": "0", "estimated_days": 5},
            context={"project": project},
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("proposed_price", serializer.errors)

    def test_hourly_project_requires_hourly_rate(self):
        project = SimpleNamespace(pricing_type=Project.PricingType.HOURLY)
        serializer = ProposalCreateSerializer(
            data={"proposed_price": "100", "estimated_days": 5},
            context={"project": project},
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("proposed_hourly_price", serializer.errors)

    def test_valid_fixed_price_proposal(self):
        project = SimpleNamespace(pricing_type=Project.PricingType.FIXED)
        serializer = ProposalCreateSerializer(
            data={"proposed_price": "250.00", "estimated_days": 7},
            context={"project": project},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)



class AdditionalProjectWriteSerializerTests(SimpleTestCase):

    def test_invalid_pricing_type_is_rejected(self):
        serializer = ProjectWriteSerializer(data={
            "pricing_type": "Auction",
            "status": Project.Status.DRAFT,
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("pricing_type", serializer.errors)

    def test_negative_minimum_budget_is_rejected(self):
        serializer = ProjectWriteSerializer(data={
            "status": Project.Status.DRAFT,
            "budget_min": "-1",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("budget_min", serializer.errors)

    def test_negative_maximum_budget_is_rejected(self):
        serializer = ProjectWriteSerializer(data={
            "status": Project.Status.DRAFT,
            "budget_max": "-1",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("budget_max", serializer.errors)

    def test_open_status_is_rejected_on_project_creation(self):
        serializer = ProjectWriteSerializer(data={
            "status": Project.Status.OPEN,
            "title": "A valid title",
            "description": "A valid description",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("status", serializer.errors)

    def test_project_status_cannot_be_arbitrary(self):
        serializer = ProjectWriteSerializer(data={
            "status": "Archived",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("status", serializer.errors)

    def test_status_cannot_be_changed_through_project_update(self):
        project = SimpleNamespace(
            title="Title",
            description="Description",
            pricing_type=Project.PricingType.FIXED,
            budget_min=10,
            budget_max=20,
            status=Project.Status.DRAFT,
            categories=SimpleNamespace(exists=lambda: True),
            skills=SimpleNamespace(exists=lambda: True),
        )

        serializer = ProjectWriteSerializer(
            project,
            data={"status": Project.Status.DRAFT},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("status", serializer.errors)

    def test_open_project_cannot_be_updated_with_blank_title(self):
        project = SimpleNamespace(
            title="Existing title",
            description="Existing description",
            pricing_type=Project.PricingType.FIXED,
            budget_min=100,
            budget_max=200,
            status=Project.Status.OPEN,
            categories=SimpleNamespace(exists=lambda: True),
            skills=SimpleNamespace(exists=lambda: True),
        )

        serializer = ProjectWriteSerializer(
            project,
            data={"title": "   "},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("title", serializer.errors)

    def test_open_project_cannot_remove_all_categories(self):
        project = SimpleNamespace(
            title="Existing title",
            description="Existing description",
            pricing_type=Project.PricingType.FIXED,
            budget_min=100,
            budget_max=200,
            status=Project.Status.OPEN,
            categories=SimpleNamespace(exists=lambda: True),
            skills=SimpleNamespace(exists=lambda: True),
        )

        serializer = ProjectWriteSerializer(
            project,
            data={"categories": []},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("categories", serializer.errors)
