from datetime import date, datetime, time

from django.utils import timezone

"""Reusable helper functions for availability tests."""


def make_datetime(
    target_date: date,
    hour: int,
    minute: int = 0,
) -> datetime:
    """Create a timezone-aware datetime for the given date."""
    return timezone.make_aware(datetime.combine(target_date, time(hour, minute)))
