"""Tests for converting working hours into datetime intervals."""

from datetime import date, datetime, time

from django.test import TestCase
from django.utils import timezone

from artists.models import ProfessionalProfile
from availability.models import WorkingHours
from availability.services import get_working_intervals_for_date
from studios.models import Studio, StudioMembership
from users.models import User


class GetWorkingIntervalsForDateTests(TestCase):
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

    def test_returns_single_working_interval(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        target_date = date(2026, 12, 7)

        expected = [
            (
                timezone.make_aware(datetime(2026, 12, 7, 9, 0)),
                timezone.make_aware(datetime(2026, 12, 7, 17, 0)),
            ),
        ]

        result = get_working_intervals_for_date(
            membership=self.membership,
            target_date=target_date,
        )

        self.assertEqual(result, expected)

    def test_returns_multiple_working_intervals(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(13, 0),
            end_time=time(17, 0),
            is_active=True,
        )
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(12, 0),
            is_active=True,
        )

        target_date = date(2026, 12, 7)

        expected = [
            (
                timezone.make_aware(datetime(2026, 12, 7, 9, 0)),
                timezone.make_aware(datetime(2026, 12, 7, 12, 0)),
            ),
            (
                timezone.make_aware(datetime(2026, 12, 7, 13, 0)),
                timezone.make_aware(datetime(2026, 12, 7, 17, 0)),
            ),
        ]

        result = get_working_intervals_for_date(
            membership=self.membership,
            target_date=target_date,
        )

        self.assertEqual(result, expected)

    def test_returns_timezone_aware_datetimes(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        target_date = date(2026, 12, 7)

        result = get_working_intervals_for_date(
            membership=self.membership,
            target_date=target_date,
        )

        self.assertEqual(len(result), 1)

        start, end = result[0]

        self.assertTrue(timezone.is_aware(start))
        self.assertTrue(timezone.is_aware(end))

    def test_returns_empty_list_when_no_working_hours(self):
        target_date = date(2026, 12, 7)

        result = get_working_intervals_for_date(
            membership=self.membership,
            target_date=target_date,
        )

        self.assertEqual(result, [])
