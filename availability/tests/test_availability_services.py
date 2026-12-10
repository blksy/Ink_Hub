from datetime import datetime

from django.test import SimpleTestCase
from django.utils import timezone

from availability.services import subtract_interval


class SubtractIntervalTests(SimpleTestCase):
    @staticmethod
    def make_datetime(hour: int, minute: int = 0) -> datetime:
        """Create an aware datetime for the fixed test date."""
        return timezone.make_aware(datetime(2026, 12, 7, hour, minute))

    def test_non_overlapping_interval_before_work(self):
        # Arrange
        working_interval = (
            self.make_datetime(9),
            self.make_datetime(17),
        )

        blocked_interval = (
            self.make_datetime(6),
            self.make_datetime(8),
        )

        expected = [working_interval]

        # Act
        result = subtract_interval(
            working_interval,
            blocked_interval,
        )

        # Assert
        self.assertEqual(result, expected)

    def test_non_overlapping_interval_after_work(self):
        working_interval = (
            self.make_datetime(9),
            self.make_datetime(17),
        )

        blocked_interval = (
            self.make_datetime(18),
            self.make_datetime(20),
        )

        expected = [working_interval]

        result = subtract_interval(
            working_interval,
            blocked_interval,
        )

        self.assertEqual(result, expected)

    def test_adjacent_interval_before_work(self):
        working_interval = (
            self.make_datetime(9),
            self.make_datetime(17),
        )

        blocked_interval = (
            self.make_datetime(7),
            self.make_datetime(9),
        )

        expected = [working_interval]

        result = subtract_interval(
            working_interval,
            blocked_interval,
        )

        self.assertEqual(result, expected)

    def test_adjacent_interval_after_work(self):
        working_interval = (
            self.make_datetime(9),
            self.make_datetime(17),
        )

        blocked_interval = (
            self.make_datetime(17),
            self.make_datetime(19),
        )

        expected = [working_interval]

        result = subtract_interval(
            working_interval,
            blocked_interval,
        )

        self.assertEqual(result, expected)

    def test_overlap_at_start_of_work(self):
        working_interval = (
            self.make_datetime(9),
            self.make_datetime(17),
        )

        blocked_interval = (
            self.make_datetime(7),
            self.make_datetime(10),
        )

        expected = [
            (self.make_datetime(10), self.make_datetime(17)),
        ]

        result = subtract_interval(
            working_interval,
            blocked_interval,
        )

        self.assertEqual(result, expected)

    def test_overlap_at_end_of_work(self):
        working_interval = (
            self.make_datetime(9),
            self.make_datetime(17),
        )

        blocked_interval = (
            self.make_datetime(16),
            self.make_datetime(18),
        )

        expected = [
            (self.make_datetime(9), self.make_datetime(16)),
        ]

        result = subtract_interval(
            working_interval,
            blocked_interval,
        )

        self.assertEqual(result, expected)

    def test_blocked_interval_inside_work(self):
        working_interval = (
            self.make_datetime(9),
            self.make_datetime(17),
        )

        blocked_interval = (
            self.make_datetime(11),
            self.make_datetime(15),
        )

        expected = [
            (self.make_datetime(9), self.make_datetime(11)),
            (self.make_datetime(15), self.make_datetime(17)),
        ]

        result = subtract_interval(
            working_interval,
            blocked_interval,
        )

        self.assertEqual(result, expected)

    def test_blocked_interval_covers_entire_work(self):
        working_interval = (
            self.make_datetime(9),
            self.make_datetime(17),
        )

        blocked_interval = (
            self.make_datetime(8),
            self.make_datetime(18),
        )

        expected = []

        result = subtract_interval(
            working_interval,
            blocked_interval,
        )

        self.assertEqual(result, expected)
