"""Tests for time off retrieval and date boundary filtering."""

from datetime import date, datetime

from django.test import TestCase
from django.utils import timezone

from artists.models import ProfessionalProfile
from availability.models import TimeOff
from availability.services import get_time_off_for_date
from studios.models import Studio, StudioMembership
from users.models import User


class GetTimeOffForDateTests(TestCase):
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

    @staticmethod
    def make_datetime(
        day: int,
        hour: int = 0,
        minute: int = 0,
    ) -> datetime:
        """Create an aware datetime in December 2026."""
        return timezone.make_aware(datetime(2026, 12, day, hour, minute))

    def test_returns_time_off_within_target_date(self):
        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(7, 10),
            end_at=self.make_datetime(7, 14),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [expected_time_off],
        )

    def test_returns_multiday_time_off(self):
        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(6, 9),
            end_at=self.make_datetime(8, 17),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [expected_time_off],
        )

    def test_returns_time_off_starting_previous_day(self):
        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(6, 20),
            end_at=self.make_datetime(7, 10),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [expected_time_off],
        )

    def test_returns_time_off_ending_next_day(self):
        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(7, 15),
            end_at=self.make_datetime(8, 10),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [expected_time_off],
        )

    def test_excludes_time_off_outside_target_date(self):
        # Ends exactly at the beginning of the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(6, 20),
            end_at=self.make_datetime(7),
        )

        # Starts exactly at the end of the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(8),
            end_at=self.make_datetime(8, 10),
        )

        # Entirely before the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(6, 8),
            end_at=self.make_datetime(6, 12),
        )

        # Entirely after the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(9, 8),
            end_at=self.make_datetime(9, 12),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(result, [])

    def test_excludes_time_off_from_other_memberships(self):
        other_user = User.objects.create_user(
            email="other@example.com",
            password="testpass123",
            role=User.Role.PROFESSIONAL,
        )
        other_professional = ProfessionalProfile.objects.create(
            user=other_user,
        )
        other_membership = StudioMembership.objects.create(
            studio=self.studio,
            professional=other_professional,
            role=StudioMembership.Role.EMPLOYEE,
            status=StudioMembership.Status.ACTIVE,
        )

        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(7, 10),
            end_at=self.make_datetime(7, 14),
        )

        TimeOff.objects.create(
            membership=other_membership,
            start_at=self.make_datetime(7, 10),
            end_at=self.make_datetime(7, 14),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [expected_time_off],
        )

    def test_returns_empty_queryset_when_no_time_off(self):
        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(result, [])
