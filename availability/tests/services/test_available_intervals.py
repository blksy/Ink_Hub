"""Tests for daily professional availability calculation."""

from datetime import time

from availability.models import TimeOff, WorkingHours
from availability.services import get_available_intervals_for_date
from availability.tests.base import AvailabilityTestCase
from availability.tests.helpers import make_datetime


class GetAvailableIntervalsForDateTests(AvailabilityTestCase):
    def test_returns_working_intervals_when_no_time_off(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        expected = [
            (make_datetime(self.target_date, 9), make_datetime(self.target_date, 17)),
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
            start_at=make_datetime(self.target_date, 11),
            end_at=make_datetime(self.target_date, 13),
        )

        expected = [
            (make_datetime(self.target_date, 9), make_datetime(self.target_date, 11)),
            (make_datetime(self.target_date, 13), make_datetime(self.target_date, 17)),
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
            start_at=make_datetime(self.target_date, 8),
            end_at=make_datetime(self.target_date, 18),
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
            start_at=make_datetime(self.target_date, 8),
            end_at=make_datetime(self.target_date, 11),
        )

        expected = [
            (make_datetime(self.target_date, 11), make_datetime(self.target_date, 17)),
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
            start_at=make_datetime(self.target_date, 15),
            end_at=make_datetime(self.target_date, 19),
        )

        expected = [
            (make_datetime(self.target_date, 9), make_datetime(self.target_date, 15)),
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
            start_at=make_datetime(self.target_date, 10),
            end_at=make_datetime(self.target_date, 11),
        )

        TimeOff.objects.create(
            membership=self.membership,
            start_at=make_datetime(self.target_date, 13),
            end_at=make_datetime(self.target_date, 14),
        )

        expected = [
            (make_datetime(self.target_date, 9), make_datetime(self.target_date, 10)),
            (make_datetime(self.target_date, 11), make_datetime(self.target_date, 13)),
            (make_datetime(self.target_date, 14), make_datetime(self.target_date, 17)),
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
            start_at=make_datetime(self.target_date, 11),
            end_at=make_datetime(self.target_date, 14),
        )

        expected = [
            (make_datetime(self.target_date, 9), make_datetime(self.target_date, 11)),
            (make_datetime(self.target_date, 14), make_datetime(self.target_date, 17)),
        ]

        result = get_available_intervals_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertEqual(result, expected)

    def test_preserves_working_intervals_when_time_off_is_before_work(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=self.target_date.weekday(),
            start_time=time(9, 0),
            end_time=time(17, 0),
        )

        TimeOff.objects.create(
            membership=self.membership,
            start_at=make_datetime(self.target_date, 7),
            end_at=make_datetime(self.target_date, 8),
        )

        result = get_available_intervals_for_date(
            self.membership,
            self.target_date,
        )

        expected = [
            (
                make_datetime(self.target_date, 9),
                make_datetime(self.target_date, 17),
            ),
        ]

        self.assertEqual(result, expected)

    def test_preserves_working_intervals_when_time_off_is_after_work(self):
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=self.target_date.weekday(),
            start_time=time(9, 0),
            end_time=time(17, 0),
        )

        TimeOff.objects.create(
            membership=self.membership,
            start_at=make_datetime(self.target_date, 18),
            end_at=make_datetime(self.target_date, 19),
        )

        result = get_available_intervals_for_date(
            self.membership,
            self.target_date,
        )

        expected = [
            (
                make_datetime(self.target_date, 9),
                make_datetime(self.target_date, 17),
            ),
        ]

        self.assertEqual(result, expected)
