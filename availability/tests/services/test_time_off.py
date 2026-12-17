"""Tests for time off retrieval and date boundary filtering."""

from datetime import date

from artists.models import ProfessionalProfile
from availability.models import TimeOff
from availability.services import get_time_off_for_date
from availability.tests.base import AvailabilityTestCase
from availability.tests.helpers import make_datetime
from studios.models import StudioMembership
from users.models import User


class GetTimeOffForDateTests(AvailabilityTestCase):
    def test_returns_time_off_within_target_date(self):
        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=make_datetime(self.target_date, 10),
            end_at=make_datetime(self.target_date, 14),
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
            start_at=make_datetime(date(2026, 12, 6), 9),
            end_at=make_datetime(date(2026, 12, 8), 17),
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
            start_at=make_datetime(date(2026, 12, 6), 20),
            end_at=make_datetime(self.target_date, 10),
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
            start_at=make_datetime(self.target_date, 15),
            end_at=make_datetime(date(2026, 12, 8), 10),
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
            start_at=make_datetime(date(2026, 12, 6), 20),
            end_at=make_datetime(self.target_date, 0),
        )

        # Starts exactly at the end of the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=make_datetime(date(2026, 12, 8), 0),
            end_at=make_datetime(date(2026, 12, 8), 10),
        )

        # Entirely before the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=make_datetime(date(2026, 12, 6), 8),
            end_at=make_datetime(date(2026, 12, 6), 12),
        )

        # Entirely after the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=make_datetime(date(2026, 12, 9), 8),
            end_at=make_datetime(date(2026, 12, 9), 12),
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
            start_at=make_datetime(self.target_date, 10),
            end_at=make_datetime(self.target_date, 14),
        )

        TimeOff.objects.create(
            membership=other_membership,
            start_at=make_datetime(self.target_date, 10),
            end_at=make_datetime(self.target_date, 14),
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
