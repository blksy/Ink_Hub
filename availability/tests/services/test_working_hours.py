"""Tests for daily working hours retrieval and filtering."""

from datetime import time

from availability.models import WorkingHours
from availability.services import get_working_hours_for_date
from availability.tests.base import AvailabilityTestCase
from availability.tests.factories import create_membership


class GetWorkingHoursForDateTests(AvailabilityTestCase):
    def test_returns_working_hours_for_correct_weekday(self):
        monday_hours = WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=1,
            start_time=time(10, 0),
            end_time=time(18, 0),
            is_active=True,
        )
        WorkingHours.objects.create(
            membership=self.membership,
            weekday=2,
            start_time=time(8, 0),
            end_time=time(14, 0),
            is_active=True,
        )

        result = get_working_hours_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )
        self.assertQuerySetEqual(result, [monday_hours])

    def test_excludes_inactive_working_hours(self):
        active_hours = WorkingHours.objects.create(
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
            is_active=False,
        )

        result = get_working_hours_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(result, [active_hours])

    def test_excludes_other_memberships(self):
        other_membership = create_membership(
            studio=self.studio,
            email="other@example.com",
        )

        expected_hours = WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
            is_active=True,
        )

        WorkingHours.objects.create(
            membership=other_membership,
            weekday=0,
            start_time=time(10, 0),
            end_time=time(18, 0),
            is_active=True,
        )

        result = get_working_hours_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(result, [expected_hours])

    def test_returns_working_hours_ordered_by_start_time(self):
        afternoon_hours = WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(15, 0),
            end_time=time(18, 0),
            is_active=True,
        )
        morning_hours = WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(9, 0),
            end_time=time(11, 0),
            is_active=True,
        )
        midday_hours = WorkingHours.objects.create(
            membership=self.membership,
            weekday=0,
            start_time=time(12, 0),
            end_time=time(14, 0),
            is_active=True,
        )

        result = get_working_hours_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [morning_hours, midday_hours, afternoon_hours],
        )

    def test_returns_empty_queryset_when_no_working_hours(self):

        result = get_working_hours_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(result, [])
