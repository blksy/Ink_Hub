from datetime import date

from django.test import TestCase

from availability.tests.factories import create_membership
from studios.models import Studio


class AvailabilityTestCase(TestCase):
    """Provide shared test data for availability tests."""

    @classmethod
    def setUpTestData(cls):
        cls.studio = Studio.objects.create(
            name="Dark Ink Studio",
            location="Poznan",
        )
        cls.membership = create_membership(
            studio=cls.studio,
            email="professional@example.com",
        )

        cls.professional = cls.membership.professional
        cls.user = cls.professional.user

        cls.target_date = date(2026, 12, 7)
