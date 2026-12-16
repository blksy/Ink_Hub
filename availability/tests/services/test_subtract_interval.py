"""Tests for time interval subtraction."""

from datetime import datetime

from django.test import SimpleTestCase
from django.utils import timezone

from availability.services import subtract_interval


class SubtractIntervalTests(SimpleTestCase):
    @staticmethod
    def make_datetime(hour: int, minute: int = 0) -> datetime:
        """Create an aware datetime for the fixed test date."""
        return timezone.make_aware(datetime(2026, 12, 7, hour, minute))

    def test_subtract_interval_scenarios(self):
        cases = [
            (
                "before_work",
                (6, 8),
                [(9, 17)],
            ),
            (
                "after_work",
                (18, 20),
                [(9, 17)],
            ),
            (
                "adjacent_before",
                (7, 9),
                [(9, 17)],
            ),
            (
                "adjacent_after",
                (17, 19),
                [(9, 17)],
            ),
            (
                "overlap_start",
                (7, 10),
                [(10, 17)],
            ),
            (
                "overlap_end",
                (16, 18),
                [(9, 16)],
            ),
            (
                "inside_work",
                (11, 15),
                [(9, 11), (15, 17)],
            ),
            (
                "covers_entire_work",
                (8, 18),
                [],
            ),
        ]
        working_interval = (
            self.make_datetime(9),
            self.make_datetime(17),
        )
        for name, blocked, expected in cases:
            with self.subTest(scenario=name):
                blocked_start, blocked_end = blocked

                blocked_interval = (
                    self.make_datetime(blocked_start),
                    self.make_datetime(blocked_end),
                )

                expected_intervals = [
                    (self.make_datetime(start), self.make_datetime(end))
                    for start, end in expected
                ]

                result = subtract_interval(
                    working_interval,
                    blocked_interval,
                )

                self.assertEqual(result, expected_intervals)
