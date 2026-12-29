"""Tests for merging overlapping and adjacent datetime intervals."""

from datetime import date

from django.test import SimpleTestCase

from availability.services import merge_adjacent_intervals
from availability.tests.helpers import make_datetime


class MergeAdjacentIntervalsTests(SimpleTestCase):
    """Test merging of overlapping and adjacent intervals."""

    target_date = date(2026, 12, 7)

    def test_returns_empty_list_when_no_intervals(self):
        intervals = []

        result = merge_adjacent_intervals(intervals)

        self.assertEqual(result, [])

    def test_merges_intervals_correctly(self):
        cases = [
            (
                "single_interval",
                [(9, 17)],
                [(9, 17)],
            ),
            (
                "adjacent_intervals",
                [(9, 12), (12, 17)],
                [(9, 17)],
            ),
            (
                "overlapping_intervals",
                [(9, 13), (11, 17)],
                [(9, 17)],
            ),
            (
                "disjoint_intervals",
                [(9, 12), (13, 17)],
                [(9, 12), (13, 17)],
            ),
            (
                "contained_intervals",
                [(9, 17), (11, 14)],
                [(9, 17)],
            ),
            (
                "identical_intervals",
                [(9, 17), (9, 17)],
                [(9, 17)],
            ),
            (
                "unsorted_intervals",
                [(12, 17), (9, 12)],
                [(9, 17)],
            ),
            (
                "chain_merging",
                [(9, 11), (11, 13), (13, 17)],
                [(9, 17)],
            ),
        ]

        for name, intervals, expected in cases:
            with self.subTest(scenario=name):
                datetime_intervals = [
                    (
                        make_datetime(self.target_date, start),
                        make_datetime(self.target_date, end),
                    )
                    for start, end in intervals
                ]

                expected_intervals = [
                    (
                        make_datetime(self.target_date, start),
                        make_datetime(self.target_date, end),
                    )
                    for start, end in expected
                ]

                result = merge_adjacent_intervals(datetime_intervals)

                self.assertEqual(result, expected_intervals)

    def test_does_not_modify_original_intervals(self):
        intervals = [
            (
                make_datetime(self.target_date, 12),
                make_datetime(self.target_date, 17),
            ),
            (
                make_datetime(self.target_date, 9),
                make_datetime(self.target_date, 12),
            ),
        ]

        original_intervals = intervals.copy()

        merge_adjacent_intervals(intervals)

        self.assertEqual(intervals, original_intervals)
