
from contextlib import contextmanager
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User, ClientProfile, FreelancerProfile
from marketplace.models import Skill, FreelancerSkill


class ProfileAPITests(TestCase):

    def setUp(self):
        self.api = APIClient()
        self.url = reverse("user-profile")

        self.admin_permission_patch = patch(
            "accounts.permissions.is_admin_user",
            return_value=False,
        )
        self.admin_permission_patch.start()
        self.addCleanup(self.admin_permission_patch.stop)

        self.client_user = self.create_user("client")
        self.freelancer_user = self.create_user("freelancer")
        self.outsider_user = self.create_user("outsider")

        self.client_profile = ClientProfile.objects.create(
            user=self.client_user,
            company_name="Test Company",
            description="Test client profile",
        )

        self.freelancer_profile = FreelancerProfile.objects.create(
            user=self.freelancer_user,
            certificates="Python Certificate",
            bio="Backend developer",
            location="Test City",
            education="Computer Engineering",
            headline="Django Developer",
        )

        self.skill_python = Skill.objects.create(
            skill_name="Python",
        )
        self.skill_django = Skill.objects.create(
            skill_name="Django",
        )

        FreelancerSkill.objects.create(
            freelancer=self.freelancer_profile,
            skill=self.skill_python,
            proficiency_level=FreelancerSkill.Proficiency.ADVANCED,
        )

        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------

    def create_user(self, username):
        return User.objects.create(
            username=username,
            email=f"{username}@example.com",
            phonenumber=None,
            password_hash="test-password-hash",
            created_at=timezone.now(),
            account_status="Active",
            first_name=username.title(),
            last_name="Test",
        )

    def authenticate(self, user):
        self.api.force_authenticate(user=user)

    def set_active_role(self, role):
        session = self.api.session
        session["marketplace_active_role"] = role
        session.save()

    @contextmanager
    def mock_role(self, active_role):
        def role_check(user, role_name):
            return role_name == active_role

        with (
            patch(
                "accounts.permissions.has_role",
                side_effect=role_check,
            ),
            patch(
                "marketplace.views.has_role",
                side_effect=role_check,
            ),
            patch(
                "marketplace.serializers.has_role",
                side_effect=role_check,
            ),
        ):
            yield

    # =========================================================
    # GET TESTS
    # =========================================================

    def test_freelancer_can_get_own_profile(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        with self.mock_role("Freelancer"):
            response = self.api.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["user_id"],
            self.freelancer_user.user_id,
        )
        self.assertEqual(
            response.data["headline"],
            "Django Developer",
        )
        self.assertEqual(
            response.data["bio"],
            "Backend developer",
        )
        self.assertEqual(
            response.data["location"],
            "Test City",
        )
        self.assertEqual(
            response.data["education"],
            "Computer Engineering",
        )
        self.assertEqual(
            response.data["certificates"],
            "Python Certificate",
        )

    def test_freelancer_profile_contains_skills_and_proficiencies(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        with self.mock_role("Freelancer"):
            response = self.api.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn(
            self.skill_python.skill_id,
            response.data["skills"],
        )

        proficiencies = response.data["skill_proficiencies"]

        self.assertEqual(len(proficiencies), 1)
        self.assertEqual(
            proficiencies[0]["skill_id"],
            self.skill_python.skill_id,
        )
        self.assertEqual(
            proficiencies[0]["skill_name"],
            "Python",
        )
        self.assertEqual(
            proficiencies[0]["proficiency_level"],
            FreelancerSkill.Proficiency.ADVANCED,
        )

    def test_client_can_get_own_profile(self):
        self.authenticate(self.client_user)
        self.set_active_role("client")

        with self.mock_role("Client"):
            response = self.api.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["user_id"],
            self.client_user.user_id,
        )
        self.assertEqual(
            response.data["company_name"],
            "Test Company",
        )
        self.assertEqual(
            response.data["company_description"],
            "Test client profile",
        )

    def test_user_without_client_or_freelancer_role_gets_forbidden(self):
        self.authenticate(self.outsider_user)
        self.set_active_role("freelancer")

        with self.mock_role(None):
            response = self.api.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    # =========================================================
    # PATCH TESTS
    # =========================================================

    def test_freelancer_can_update_basic_profile_fields(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        payload = {
            "first_name": "Updated",
            "last_name": "Freelancer",
            "headline": "Senior Backend Developer",
            "bio": "Experienced Django developer",
            "location": "Berlin",
            "education": "Master of Computer Science",
            "certificates": "Python, Django",
        }

        with self.mock_role("Freelancer"):
            response = self.api.patch(
                self.url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.freelancer_user.refresh_from_db()
        self.freelancer_profile.refresh_from_db()

        self.assertEqual(
            self.freelancer_user.first_name,
            "Updated",
        )
        self.assertEqual(
            self.freelancer_user.last_name,
            "Freelancer",
        )
        self.assertEqual(
            self.freelancer_profile.headline,
            "Senior Backend Developer",
        )
        self.assertEqual(
            self.freelancer_profile.bio,
            "Experienced Django developer",
        )
        self.assertEqual(
            self.freelancer_profile.location,
            "Berlin",
        )
        self.assertEqual(
            self.freelancer_profile.education,
            "Master of Computer Science",
        )
        self.assertEqual(
            self.freelancer_profile.certificates,
            "Python, Django",
        )

    def test_freelancer_can_update_skills_and_proficiencies(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        payload = {
            "skills": [
                self.skill_python.skill_id,
                self.skill_django.skill_id,
            ],
            "skill_proficiencies": [
                {
                    "skill_id": self.skill_python.skill_id,
                    "proficiency_level": "Advanced",
                },
                {
                    "skill_id": self.skill_django.skill_id,
                    "proficiency_level": "Intermediate",
                },
            ],
        }

        with self.mock_role("Freelancer"):
            response = self.api.patch(
                self.url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        skill_links = FreelancerSkill.objects.filter(
            freelancer=self.freelancer_profile,
        ).select_related("skill")

        self.assertEqual(skill_links.count(), 2)

        proficiency_by_name = {
            item.skill.skill_name: item.proficiency_level
            for item in skill_links
        }

        self.assertEqual(
            proficiency_by_name["Python"],
            FreelancerSkill.Proficiency.ADVANCED,
        )
        self.assertEqual(
            proficiency_by_name["Django"],
            FreelancerSkill.Proficiency.INTERMEDIATE,
        )

    def test_freelancer_can_clear_all_skills(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        payload = {
            "skills": [],
            "skill_proficiencies": [],
        }

        with self.mock_role("Freelancer"):
            response = self.api.patch(
                self.url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(
            FreelancerSkill.objects.filter(
                freelancer=self.freelancer_profile,
            ).exists()
        )

    def test_skill_proficiencies_without_skills_are_rejected(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        payload = {
            "skill_proficiencies": [
                {
                    "skill_id": self.skill_python.skill_id,
                    "proficiency_level": "Advanced",
                },
            ],
        }

        with self.mock_role("Freelancer"):
            response = self.api.patch(
                self.url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_mismatched_skills_and_proficiencies_are_rejected(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        payload = {
            "skills": [
                self.skill_python.skill_id,
            ],
            "skill_proficiencies": [
                {
                    "skill_id": self.skill_django.skill_id,
                    "proficiency_level": "Advanced",
                },
            ],
        }

        with self.mock_role("Freelancer"):
            response = self.api.patch(
                self.url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_invalid_skill_proficiency_level_is_rejected(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        payload = {
            "skills": [
                self.skill_python.skill_id,
            ],
            "skill_proficiencies": [
                {
                    "skill_id": self.skill_python.skill_id,
                    "proficiency_level": "Expert",
                },
            ],
        }

        with self.mock_role("Freelancer"):
            response = self.api.patch(
                self.url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_client_can_update_company_profile(self):
        self.authenticate(self.client_user)
        self.set_active_role("client")

        payload = {
            "company_name": "Updated Company",
            "company_description": "Updated company description",
        }

        with self.mock_role("Client"):
            response = self.api.patch(
                self.url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.client_profile.refresh_from_db()

        self.assertEqual(
            self.client_profile.company_name,
            "Updated Company",
        )
        self.assertEqual(
            self.client_profile.description,
            "Updated company description",
        )

    def test_freelancer_cannot_update_client_fields(self):
        self.authenticate(self.freelancer_user)
        self.set_active_role("freelancer")

        payload = {
            "company_name": "Unauthorized Company",
        }

        with self.mock_role("Freelancer"):
            response = self.api.patch(
                self.url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_client_cannot_update_freelancer_fields(self):
        self.authenticate(self.client_user)
        self.set_active_role("client")

        payload = {
            "headline": "Unauthorized Headline",
        }

        with self.mock_role("Client"):
            response = self.api.patch(
                self.url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
