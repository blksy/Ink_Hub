"""Tests for converting working hours into datetime intervals."""

from datetime import time

from django.utils import timezone

from availability.models import WorkingHours
from availability.services import get_working_intervals_for_date
from availability.tests.base import AvailabilityTestCase
from availability.tests.helpers import make_datetime


class GetWorkingIntervalsForDateTests(AvailabilityTestCase):
    def test_returns_single_working_interval(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        expected = [
            (
                make_datetime(self.target_date, 9),
                make_datetime(self.target_date, 17),
            ),
        ]

        result = get_working_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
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

        expected = [
            (
                make_datetime(self.target_date, 9),
                make_datetime(self.target_date, 12),
            ),
            (
                make_datetime(self.target_date, 13),
                make_datetime(self.target_date, 17),
            ),
        ]

        result = get_working_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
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

        result = get_working_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(len(result), 1)

        start, end = result[0]

        self.assertTrue(timezone.is_aware(start))
        self.assertTrue(timezone.is_aware(end))

    def test_returns_empty_list_when_no_working_hours(self):
        result = get_working_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(result, [])
