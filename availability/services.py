from datetime import date, datetime, time, timedelta

from django.db.models import QuerySet
from datetime import date, datetime
from django.utils import timezone

from availability.models import WorkingHours, TimeOff
from studios.models import StudioMembership


def get_working_hours_for_date(
    membership: StudioMembership,
    target_date: date,
) -> QuerySet[WorkingHours]:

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

    day_start = timezone.make_aware(
        datetime.combine(target_date, time.min)
    )

    next_date = target_date + timedelta(days=1)

    day_end = timezone.make_aware(
        datetime.combine(next_date, time.min)
    )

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
