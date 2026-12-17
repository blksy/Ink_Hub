"""Tests for time interval subtraction."""

from datetime import date

from django.test import SimpleTestCase

from availability.services import subtract_interval
from availability.tests.helpers import make_datetime


class SubtractIntervalTests(SimpleTestCase):
    target_date = date(2026, 12, 7)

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
            make_datetime(self.target_date, 9),
            make_datetime(self.target_date, 17),
        )
        for name, blocked, expected in cases:
            with self.subTest(scenario=name):
                blocked_start, blocked_end = blocked

                blocked_interval = (
                    make_datetime(self.target_date, blocked_start),
                    make_datetime(self.target_date, blocked_end),
                )

                expected_intervals = [
                    (
                        make_datetime(self.target_date, start),
                        make_datetime(self.target_date, end),
                    )
                    for start, end in expected
                ]

                result = subtract_interval(
                    working_interval,
                    blocked_interval,
                )

                self.assertEqual(result, expected_intervals)
