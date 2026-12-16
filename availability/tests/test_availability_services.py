from datetime import date, datetime, time

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from artists.models import ProfessionalProfile
from availability.models import TimeOff, WorkingHours
from availability.services import (
    get_available_intervals_for_date,
    get_time_off_for_date,
    get_working_hours_for_date,
    get_working_intervals_for_date,
    subtract_interval,
)
from studios.models import Studio, StudioMembership
from users.models import User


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


class GetWorkingHoursForDateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="professional@example.com",
            password="testpass123",
            role=User.Role.PROFESSIONAL,
        )
        cls.professional = ProfessionalProfile.objects.create(user=cls.user)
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
        target_date = date(2026, 12, 7)

        result = get_working_hours_for_date(
            membership=self.membership, target_date=target_date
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

        target_date = date(2026, 12, 7)

        result = get_working_hours_for_date(
            membership=self.membership, target_date=target_date
        )

        self.assertQuerySetEqual(result, [active_hours])

    def test_excludes_other_memberships(self):
        other_user = User.objects.create_user(
            email="other@example.com",
            password="testpass123",
            role=User.Role.PROFESSIONAL,
        )
        other_professional = ProfessionalProfile.objects.create(user=other_user)
        other_membership = StudioMembership.objects.create(
            studio=self.studio,
            professional=other_professional,
            role=StudioMembership.Role.EMPLOYEE,
            status=StudioMembership.Status.ACTIVE,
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

        target_date = date(2026, 12, 7)

        result = get_working_hours_for_date(
            membership=self.membership, target_date=target_date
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

        target_date = date(2026, 12, 7)

        result = get_working_hours_for_date(
            membership=self.membership,
            target_date=target_date,
        )

        self.assertQuerySetEqual(
            result,
            [morning_hours, midday_hours, afternoon_hours],
        )

    def test_returns_empty_queryset_when_no_working_hours(self):
        target_date = date(2026, 12, 7)

        result = get_working_hours_for_date(
            membership=self.membership,
            target_date=target_date,
        )

        self.assertQuerySetEqual(result, [])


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


class GetTimeOffForDateTests(TestCase):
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
        cls.target_date = date(2026, 12, 7)

    @staticmethod
    def make_datetime(
        day: int,
        hour: int = 0,
        minute: int = 0,
    ) -> datetime:
        """Create an aware datetime in December 2026."""
        return timezone.make_aware(datetime(2026, 12, day, hour, minute))

    def test_returns_time_off_within_target_date(self):
        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(7, 10),
            end_at=self.make_datetime(7, 14),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [expected_time_off],
        )

    def test_returns_multiday_time_off(self):
        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(6, 9),
            end_at=self.make_datetime(8, 17),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [expected_time_off],
        )

    def test_returns_time_off_starting_previous_day(self):
        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(6, 20),
            end_at=self.make_datetime(7, 10),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [expected_time_off],
        )

    def test_returns_time_off_ending_next_day(self):
        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(7, 15),
            end_at=self.make_datetime(8, 10),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [expected_time_off],
        )

    def test_excludes_time_off_outside_target_date(self):
        # Ends exactly at the beginning of the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(6, 20),
            end_at=self.make_datetime(7),
        )

        # Starts exactly at the end of the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(8),
            end_at=self.make_datetime(8, 10),
        )

        # Entirely before the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(6, 8),
            end_at=self.make_datetime(6, 12),
        )

        # Entirely after the target date.
        TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(9, 8),
            end_at=self.make_datetime(9, 12),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(result, [])

    def test_excludes_time_off_from_other_memberships(self):
        other_user = User.objects.create_user(
            email="other@example.com",
            password="testpass123",
            role=User.Role.PROFESSIONAL,
        )
        other_professional = ProfessionalProfile.objects.create(
            user=other_user,
        )
        other_membership = StudioMembership.objects.create(
            studio=self.studio,
            professional=other_professional,
            role=StudioMembership.Role.EMPLOYEE,
            status=StudioMembership.Status.ACTIVE,
        )

        expected_time_off = TimeOff.objects.create(
            membership=self.membership,
            start_at=self.make_datetime(7, 10),
            end_at=self.make_datetime(7, 14),
        )

        TimeOff.objects.create(
            membership=other_membership,
            start_at=self.make_datetime(7, 10),
            end_at=self.make_datetime(7, 14),
        )

        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(
            result,
            [expected_time_off],
        )

    def test_returns_empty_queryset_when_no_time_off(self):
        result = get_time_off_for_date(
            membership=self.membership,
            target_date=self.target_date,
        )

        self.assertQuerySetEqual(result, [])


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
