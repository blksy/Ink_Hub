"""Models for managing professional working hours and absences."""

from django.core.exceptions import ValidationError
from django.db import models


class WorkingHours(models.Model):
    """Represent a recurring weekly working interval for a studio membership.

    Multiple non-overlapping active intervals are allowed on the same weekday.
    Inactive intervals do not block active working hours.
    """

    membership = models.ForeignKey(
        "studios.StudioMembership",
        on_delete=models.CASCADE,
        related_name="working_hours",
    )

    weekday = models.PositiveSmallIntegerField(
        choices=[
            (0, "Poniedziałek"),
            (1, "Wtorek"),
            (2, "Środa"),
            (3, "Czwartek"),
            (4, "Piątek"),
            (5, "Sobota"),
            (6, "Niedziela"),
        ]
    )

    start_time = models.TimeField()

    end_time = models.TimeField()

    is_active = models.BooleanField(default=True)

    def clean(self) -> None:
        """Validate working hours and detect overlapping active intervals.

        Raises:
            ValidationError: If the weekday is invalid, the end time
                is not after the start time, or active intervals overlap.
        """
        super().clean()

        if (
            self.start_time is not None
            and self.end_time is not None
            and self.start_time >= self.end_time
        ):
            raise ValidationError({"end_time": "End time must be after start time."})

        if self.weekday is not None and not 0 <= self.weekday <= 6:
            raise ValidationError({"weekday": "Weekday must be between 0 and 6."})

        if (
            not self.is_active
            or not self.membership_id
            or self.weekday is None
            or self.start_time is None
            or self.end_time is None
        ):
            return

        conflicting_hours = WorkingHours.objects.filter(
            membership_id=self.membership_id,
            weekday=self.weekday,
            is_active=True,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        ).exclude(pk=self.pk)

        if conflicting_hours.exists():
            raise ValidationError(
                {"start_time": "Working hours overlap with an existing interval."}
            )

    def __str__(self) -> str:
        return (
            f"{self.membership.professional} - "
            f"{self.get_weekday_display()} "
            f"({self.start_time} - {self.end_time})"
        )


class TimeOff(models.Model):
    """Represent a temporary absence for a studio membership.

    Absences may span multiple days but cannot overlap with
    another absence belonging to the same membership.
    """

    membership = models.ForeignKey(
        "studios.StudioMembership",
        on_delete=models.CASCADE,
        related_name="time_off",
    )

    start_at = models.DateTimeField()

    end_at = models.DateTimeField()

    reason = models.CharField(
        max_length=255,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def clean(self) -> None:
        """Validate the absence period and detect overlapping absences.

        Raises:
            ValidationError: If the end datetime is not after the start
                datetime or the absence overlaps an existing period.
        """
        super().clean()

        if (
            self.start_at is not None
            and self.end_at is not None
            and self.start_at >= self.end_at
        ):
            raise ValidationError({"end_at": "End time must be after start time."})
        if not self.membership_id or self.start_at is None or self.end_at is None:
            return

        conflicting_time_offs = TimeOff.objects.filter(
            membership_id=self.membership_id,
            start_at__lt=self.end_at,
            end_at__gt=self.start_at,
        ).exclude(pk=self.pk)

        if conflicting_time_offs.exists():
            raise ValidationError(
                {"start_at": ("Time off overlaps with an existing absence.")}
            )

    def __str__(self) -> str:
        return f"{self.membership.professional} - {self.start_at} to {self.end_at}"
