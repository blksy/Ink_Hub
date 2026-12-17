from datetime import date

from django.test import TestCase

from artists.models import ProfessionalProfile
from studios.models import Studio, StudioMembership
from users.models import User


class AvailabilityTestCase(TestCase):
    """Provide shared test data for availability tests."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="professional@example.com",
            password="testpass123",
            role=User.Role.PROFESSIONAL,
        )
        cls.professional = ProfessionalProfile.objects.create(
            user=cls.user,
        )
        cls.studio = Studio.objects.create(
            name="Dark Ink Studio",
            location="Poznan",
        )
        cls.membership = StudioMembership.objects.create(
            studio=cls.studio,
            professional=cls.professional,
            role=StudioMembership.Role.EMPLOYEE,
            status=StudioMembership.Status.ACTIVE,
        )
        cls.target_date = date(2026, 12, 7)
