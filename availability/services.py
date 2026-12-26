"""Business logic for calculating professional availability."""

from datetime import date, datetime, time, timedelta

from django.db.models import QuerySet
from django.utils import timezone

from availability.models import TimeOff, WorkingHours
from studios.models import StudioMembership


def get_working_hours_for_date(
    membership: StudioMembership,
    target_date: date,
) -> QuerySet[WorkingHours]:
    """Retrieve active working hours for a membership on a given date.

    Args:
        membership: The professional's studio membership.
        target_date: The date for which to retrieve working hours.

    Returns:
        A queryset of active working hours ordered by start time.
    """
    weekday = target_date.weekday()

    working_hours_qs = WorkingHours.objects.filter(
        membership=membership,
        weekday=weekday,
        is_active=True,
    ).order_by("start_time")

    return working_hours_qs


def get_working_intervals_for_date(
    membership: StudioMembership,
    target_date: date,
) -> list[tuple[datetime, datetime]]:
    """Convert working hours into timezone-aware datetime intervals.

    Intervals are constructed using Django's current time zone.

    Args:
        membership: The professional's studio membership.
        target_date: The date for which to calculate working intervals.

    Returns:
        A list of working intervals represented by start and end datetimes.
    """
    working_hours_qs = get_working_hours_for_date(
        membership,
        target_date,
    )

    intervals = []

    for working_hours in working_hours_qs:
        start = timezone.make_aware(
            datetime.combine(
                target_date,
                working_hours.start_time,
            )
        )

        end = timezone.make_aware(
            datetime.combine(
                target_date,
                working_hours.end_time,
            )
        )

        intervals.append((start, end))

    return intervals


def get_time_off_for_date(
    membership: StudioMembership,
    target_date: date,
) -> QuerySet[TimeOff]:
    """Retrieve time off periods overlapping the specified date.

    Day boundaries are calculated using Django's current time zone.

    Args:
        membership: The professional's studio membership.
        target_date: The date to check for overlapping absences.

    Returns:
        A queryset of overlapping time off periods ordered by start time.
    """
    day_start = timezone.make_aware(datetime.combine(target_date, time.min))

    next_date = target_date + timedelta(days=1)

    day_end = timezone.make_aware(datetime.combine(next_date, time.min))

    time_off_qs = TimeOff.objects.filter(
        membership=membership,
        start_at__lt=day_end,
        end_at__gt=day_start,
    ).order_by("start_at")

    return time_off_qs


def subtract_interval(
    working_interval: tuple[datetime, datetime],
    blocked_interval: tuple[datetime, datetime],
) -> list[tuple[datetime, datetime]]:
    """Subtract a blocked interval from a working interval.

    Both intervals are assumed to have valid, comparable boundaries.
    Intervals touching only at their endpoints do not overlap.

    Args:
        working_interval: The original working interval.
        blocked_interval: The interval to subtract.

    Returns:
        A list containing zero, one, or two remaining intervals.
    """
    working_start, working_end = working_interval
    blocked_start, blocked_end = blocked_interval

    if blocked_start >= working_end or blocked_end <= working_start:
        return [working_interval]

    remaining_intervals = []

    if blocked_start > working_start:
        remaining_intervals.append((working_start, blocked_start))

    if blocked_end < working_end:
        remaining_intervals.append((blocked_end, working_end))

    return remaining_intervals


def get_available_intervals_for_date(
    membership: StudioMembership,
    target_date: date,
) -> list[tuple[datetime, datetime]]:
    """Calculate available working intervals for a given date.

    Subtracts all overlapping time off periods from the
    professional's scheduled working hours.

    Existing bookings are not considered.

    Args:
        membership: The professional's studio membership.
        target_date: The date for which to calculate availability.

    Returns:
        A list of available datetime intervals in chronological order.
        An empty list if no working time remains.
    """
    available_intervals = get_working_intervals_for_date(membership, target_date)
    time_offs = get_time_off_for_date(membership, target_date)

    for time_off in time_offs:
        blocked_interval = (
            time_off.start_at,
            time_off.end_at,
        )
        new_available_intervals = []

        for available_interval in available_intervals:
            remaining_intervals = subtract_interval(
                available_interval,
                blocked_interval,
            )
            new_available_intervals.extend(remaining_intervals)

        available_intervals = new_available_intervals

    return available_intervals


def round_up_to_slot_boundary(
    value: datetime,
    step_minutes: int = 15,
) -> datetime:
    """Round a datetime up to the nearest slot boundary.

    Slot boundaries are calculated relative to midnight.
    Datetimes already aligned with the slot grid remain unchanged.
    Seconds and microseconds are taken into account when rounding.

    Args:
        value: The datetime to round up.
        step_minutes: The interval between slot boundaries in minutes.

    Returns:
        A datetime aligned with the nearest slot boundary at or
        after the original datetime.

    Raises:
        ValueError: If step_minutes is not greater than zero.
    """
    if step_minutes <= 0:
        raise ValueError("Step minutes must be greater than zero.")

    # Round up to the next full minute if necessary.
    if value.second or value.microsecond:
        value = value.replace(second=0, microsecond=0)
        value += timedelta(minutes=1)

    total_minutes = value.hour * 60 + value.minute

    remainder = total_minutes % step_minutes

    # Preserve datetimes that are already aligned with the slot grid.
    minutes_to_add = (step_minutes - remainder) % step_minutes

    return value + timedelta(minutes=minutes_to_add)


def generate_slots_for_interval(
    available_interval: tuple[datetime, datetime],
    duration_minutes: int,
    step_minutes: int = 15,
) -> list[tuple[datetime, datetime]]:
    """Generate possible appointment slots within an available interval.

    Each slot must accommodate the full service duration.
    Slots may overlap because they represent alternative
    appointment start times.

    A slot may end exactly at the end of the available interval.
    Slot generation currently starts at the interval's beginning.

    Args:
        available_interval: The start and end of the available interval.
        duration_minutes: The required service duration in minutes.
        step_minutes: The interval between consecutive slot start times
            in minutes.

    Returns:
        A chronological list of slots represented by start and end
        datetimes. An empty list if no appointment fits.

    Raises:
        ValueError: If duration_minutes or step_minutes is not
            greater than zero.
    """
    if duration_minutes <= 0:
        raise ValueError("Duration must be greater than zero.")

    if step_minutes <= 0:
        raise ValueError("Step minutes must be greater than zero.")

    available_start, available_end = available_interval

    duration = timedelta(minutes=duration_minutes)
    step = timedelta(minutes=step_minutes)

    slots = []

    current_start = available_start

    while current_start + duration <= available_end:
        current_end = current_start + duration

        slots.append((current_start, current_end))

        current_start += step

    return slots
