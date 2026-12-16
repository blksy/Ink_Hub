from django.db import IntegrityError
from django.test import TestCase

from artists.models import Category, ProfessionalProfile
from studios.models import Studio, StudioMembership
from users.models import User


class StudioModelTests(TestCase):
    def test_studio_string_representation_returns_name(self):
        studio = Studio.objects.create(
            name="Gentlemen Barber Poznań",
            location="Poznań",
        )

        self.assertEqual(str(studio), "Gentlemen Barber Poznań")

    def test_professional_can_be_studio_owner(self):
        user = User.objects.create_user(
            email="owner@example.com",
            password="testpass123",
            role=User.Role.PROFESSIONAL,
        )

        professional = ProfessionalProfile.objects.create(
            user=user,
        )

        studio = Studio.objects.create(
            name="Gentlemen Barber",
            location="Poznań",
        )

        membership = StudioMembership.objects.create(
            studio=studio,
            professional=professional,
            role=StudioMembership.Role.OWNER,
        )

        self.assertEqual(membership.studio, studio)
        self.assertEqual(membership.professional, professional)
        self.assertEqual(membership.role, StudioMembership.Role.OWNER)
        self.assertEqual(
            membership.status,
            StudioMembership.Status.ACTIVE,
        )

    def test_studio_members_contains_professional(self):
        user = User.objects.create_user(
            email="employee@example.com",
            password="testpass123",
            role=User.Role.PROFESSIONAL,
        )

        professional = ProfessionalProfile.objects.create(
            user=user,
        )

        studio = Studio.objects.create(
            name="Gentlemen Barber",
            location="Poznań",
        )

        StudioMembership.objects.create(
            studio=studio,
            professional=professional,
            role=StudioMembership.Role.EMPLOYEE,
        )

        self.assertIn(professional, studio.members.all())

    def test_membership_defaults_to_employee_and_active(self):
        user = User.objects.create_user(
            email="employee@example.com",
            password="testpass123",
            role=User.Role.PROFESSIONAL,
        )

        professional = ProfessionalProfile.objects.create(
            user=user,
        )

        studio = Studio.objects.create(
            name="Gentlemen Barber",
            location="Poznań",
        )

        membership = StudioMembership.objects.create(
            studio=studio,
            professional=professional,
        )

        self.assertEqual(
            membership.role,
            StudioMembership.Role.EMPLOYEE,
        )
        self.assertEqual(
            membership.status,
            StudioMembership.Status.ACTIVE,
        )

    def test_professional_cannot_have_duplicate_membership_in_same_studio(self):
        user = User.objects.create_user(
            email="employee@example.com",
            password="testpass123",
            role=User.Role.PROFESSIONAL,
        )

        professional = ProfessionalProfile.objects.create(
            user=user,
        )

        studio = Studio.objects.create(
            name="Gentlemen Barber",
            location="Poznań",
        )

        StudioMembership.objects.create(
            studio=studio,
            professional=professional,
            role=StudioMembership.Role.EMPLOYEE,
        )

        with self.assertRaises(IntegrityError):
            StudioMembership.objects.create(
                studio=studio,
                professional=professional,
                role=StudioMembership.Role.MANAGER,
            )

    def test_studio_can_have_categories(self):
        category = Category.objects.create(
            name="Barber",
            slug="barber",
        )

        studio = Studio.objects.create(
            name="Gentlemen Barber",
            location="Poznań",
        )

        studio.categories.add(category)

        self.assertIn(
            category,
            studio.categories.all(),
        )

    def test_studio_phone_number(self):
        studio = Studio.objects.create(
            name="Gentlemen Barber Poznań",
            location="Poznań",
            phone_number="+48123456789",
        )

        studio_from_db = Studio.objects.get(pk=studio.pk)

        self.assertEqual(
            studio_from_db.phone_number,
            "+48123456789",
        )
