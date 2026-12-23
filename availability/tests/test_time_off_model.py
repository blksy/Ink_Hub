"""Tests for time off model validation."""

from datetime import timedelta

from django.core.exceptions import ValidationError

from availability.models import TimeOff
from availability.tests.base import AvailabilityTestCase
from availability.tests.factories import create_membership
from availability.tests.helpers import make_datetime


class TimeOffModelTests(AvailabilityTestCase):
    def test_can_create_time_off(self):
        start = make_datetime(self.target_date, 10)
        end = start + timedelta(hours=2)

        time_off = TimeOff(
            membership=self.membership,
            reason="Doctor appointment",
            start_at=start,
            end_at=end,
        )

        time_off.full_clean()
        time_off.save()
        time_off.refresh_from_db()

        self.assertEqual(TimeOff.objects.count(), 1)
        self.assertEqual(time_off.start_at, start)
        self.assertEqual(time_off.end_at, end)
        self.assertEqual(time_off.reason, "Doctor appointment")
        self.assertEqual(time_off.membership_id, self.membership.pk)
        self.assertIsNotNone(time_off.created_at)

    def test_end_at_must_be_after_start_at(self):
        start = make_datetime(self.target_date, 12)
        end = start - timedelta(hours=2)

        time_off = TimeOff(
            membership=self.membership,
            start_at=start,
            end_at=end,
        )

        with self.assertRaises(ValidationError) as context:
            time_off.full_clean()

        self.assertIn("end_at", context.exception.message_dict)
        self.assertEqual(TimeOff.objects.count(), 0)

    def test_equal_start_and_end_are_rejected(self):
        start = make_datetime(self.target_date, 10)

        time_off = TimeOff(
            membership=self.membership,
            start_at=start,
            end_at=start,
        )

        with self.assertRaises(ValidationError) as context:
            time_off.full_clean()

        self.assertIn("end_at", context.exception.message_dict)
        self.assertEqual(TimeOff.objects.count(), 0)

    def test_overlapping_time_off_is_rejected(self):
        start = make_datetime(self.target_date, 10)

        first = TimeOff(
            membership=self.membership,
            start_at=start,
            end_at=start + timedelta(hours=2),
        )

        first.full_clean()
        first.save()

        second = TimeOff(
            membership=self.membership,
            start_at=start + timedelta(hours=1),
            end_at=start + timedelta(hours=3),
        )

        with self.assertRaises(ValidationError) as context:
            second.full_clean()

        self.assertIn("start_at", context.exception.message_dict)
        self.assertEqual(TimeOff.objects.count(), 1)

    def test_adjacent_time_off_is_allowed(self):
        start = make_datetime(self.target_date, 10)

        first = TimeOff(
            membership=self.membership,
            start_at=start,
            end_at=start + timedelta(hours=2),
        )

        first.full_clean()
        first.save()

        second = TimeOff(
            membership=self.membership,
            start_at=first.end_at,
            end_at=first.end_at + timedelta(hours=2),
        )

        second.full_clean()
        second.save()

        self.assertEqual(TimeOff.objects.count(), 2)

    def test_editing_existing_time_off_does_not_conflict_with_itself(self):
        start = make_datetime(self.target_date, 10)

        time_off = TimeOff(
            membership=self.membership,
            start_at=start,
            end_at=start + timedelta(hours=2),
        )

        time_off.full_clean()
        time_off.save()

        new_end = start + timedelta(hours=4)

        time_off.end_at = new_end
        time_off.full_clean()
        time_off.save()
        time_off.refresh_from_db()

        self.assertEqual(TimeOff.objects.count(), 1)
        self.assertEqual(time_off.end_at, new_end)

    def test_different_memberships_can_have_same_time_off(self):
        second_membership = create_membership(
            studio=self.studio,
            email="second_employee@example.com",
        )

        start = make_datetime(self.target_date, 10)
        end = start + timedelta(hours=2)

        first = TimeOff(
            membership=self.membership,
            start_at=start,
            end_at=end,
        )

        first.full_clean()
        first.save()

        second = TimeOff(
            membership=second_membership,
            start_at=start,
            end_at=end,
        )

        second.full_clean()
        second.save()

        self.assertEqual(TimeOff.objects.count(), 2)
        self.assertNotEqual(
            first.membership_id,
            second.membership_id,
        )

    def test_multi_day_time_off_is_allowed(self):
        start = make_datetime(self.target_date, 0)
        end = start + timedelta(days=7)

        time_off = TimeOff(
            membership=self.membership,
            start_at=start,
            end_at=end,
            reason="Vacation",
        )

        time_off.full_clean()
        time_off.save()
        time_off.refresh_from_db()

        self.assertEqual(TimeOff.objects.count(), 1)
        self.assertEqual(
            time_off.end_at - time_off.start_at,
            timedelta(days=7),
        )

    def test_time_off_inside_existing_period_is_rejected(self):
        start = make_datetime(self.target_date, 10)

        first = TimeOff(
            membership=self.membership,
            start_at=start,
            end_at=start + timedelta(hours=6),
        )

        first.full_clean()
        first.save()

        second = TimeOff(
            membership=self.membership,
            start_at=start + timedelta(hours=1),
            end_at=start + timedelta(hours=2),
        )

        with self.assertRaises(ValidationError) as context:
            second.full_clean()

        self.assertIn("start_at", context.exception.message_dict)
        self.assertEqual(TimeOff.objects.count(), 1)

    def test_reason_is_optional(self):
        start = make_datetime(self.target_date, 10)

        time_off = TimeOff(
            membership=self.membership,
            start_at=start,
            end_at=start + timedelta(hours=2),
        )

        time_off.full_clean()
        time_off.save()
        time_off.refresh_from_db()

        self.assertEqual(TimeOff.objects.count(), 1)
        self.assertEqual(time_off.reason, "")

    def test_string_representation(self):
        start = make_datetime(self.target_date, 10)
        end = start + timedelta(hours=2)

        time_off = TimeOff(
            membership=self.membership,
            start_at=start,
            end_at=end,
        )

        expected = f"{self.membership.professional} - {start} to {end}"

        self.assertEqual(str(time_off), expected)
