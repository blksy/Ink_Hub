"""Tests for daily professional availability calculation."""

from datetime import date, datetime, time

from django.test import TestCase
from django.utils import timezone

from artists.models import ProfessionalProfile
from availability.models import TimeOff, WorkingHours
from availability.services import get_available_intervals_for_date
from studios.models import Studio, StudioMembership
from users.models import User


class GetAvailableIntervalsForDateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="employee@example.com",
            role=User.Role.PROFESSIONAL,
        )
        cls.profile = ProfessionalProfile.objects.create(user=cls.user)
        cls.studio = Studio.objects.create(
            name="Dark Ink Studio",
            location="Poznan",
        )
        cls.membership = StudioMembership.objects.create(
            studio=cls.studio,
            professional=cls.profile,
            role=StudioMembership.Role.EMPLOYEE,
            status=StudioMembership.Status.ACTIVE,
        )
        cls.target_date = date(2026, 12, 7)

    @staticmethod
    def make_datetime(
        hour: int,
        minute: int = 0,
    ) -> datetime:
        return timezone.make_aware(datetime(2026, 12, 7, hour, minute))

    def test_returns_working_intervals_when_no_time_off(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        expected = [
            (self.make_datetime(9), self.make_datetime(17)),
        ]

        result = get_available_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(result, expected)

    def test_returns_empty_list_when_no_working_hours(self):
        result = get_available_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(result, [])

    def test_splits_working_interval_when_time_off_is_inside(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(11),
            end_at=self.make_datetime(13),
        )

        expected = [
            (self.make_datetime(9), self.make_datetime(11)),
            (self.make_datetime(13), self.make_datetime(17)),
        ]

        result = get_available_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(result, expected)

    def test_returns_empty_list_when_time_off_covers_working_hours(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(8),
            end_at=self.make_datetime(18),
        )

        result = get_available_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(result, [])

    def test_trims_start_of_working_interval(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(8),
            end_at=self.make_datetime(11),
        )

        expected = [
            (self.make_datetime(11), self.make_datetime(17)),
        ]

        result = get_available_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(result, expected)

    def test_trims_end_of_working_interval(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(15),
            end_at=self.make_datetime(19),
        )

        expected = [
            (self.make_datetime(9), self.make_datetime(15)),
        ]

        result = get_available_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(result, expected)

    def test_subtracts_multiple_time_offs(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(10),
            end_at=self.make_datetime(11),
        )

        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(13),
            end_at=self.make_datetime(14),
        )

        expected = [
            (self.make_datetime(9), self.make_datetime(10)),
            (self.make_datetime(11), self.make_datetime(13)),
            (self.make_datetime(14), self.make_datetime(17)),
        ]

        result = get_available_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(result, expected)

    def test_subtracts_time_off_from_multiple_working_intervals(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(12, 0),
            is_active=True,
        )

        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(13, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(11),
            end_at=self.make_datetime(14),
        )

        expected = [
            (self.make_datetime(9), self.make_datetime(11)),
            (self.make_datetime(14), self.make_datetime(17)),
        ]

        result = get_available_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(result, expected)
