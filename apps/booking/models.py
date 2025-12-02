from django.db import models

from .core.enums import RecurrencePattern, OverrideType, Weekday
from .core.validators import get_datetime_range_constraint, get_weekday_range_constraint
from .core.mixins import TimestampMixin, SessionMixin, SessionFieldsMixin, SessionPropertiesMixin


class OneTimeSession(SessionMixin, TimestampMixin):
    """
    One-time session with specific date and time.
    Can be edited or deleted completely.
    """

    class Meta:
        db_table = 'one_time_sessions'
        ordering = ['start_date', 'start_time']
        verbose_name = 'One-Time Session'
        verbose_name_plural = 'One-Time Sessions'
        indexes = [
            models.Index(fields=['start_date', 'end_date'], name='onetime_date_idx'),
            models.Index(fields=['start_date', 'start_time'], name='onetime_datetime_idx'),
        ]
        constraints = [
            get_datetime_range_constraint('onetime'),
        ]

    def __str__(self):
        return f"{self.title} - {self.start_date} {self.start_time}"

    def __repr__(self):
        return (
            f"<OneTimeSession(id={self.id}, title='{self.title}', "
            f"start={self.start_date} {self.start_time}, "
            f"end={self.end_date} {self.end_time})>"
        )


class RecurringSession(SessionMixin, TimestampMixin):
    """
    Recurring session template (weekly pattern only).

    - Repeats every week on the same day
    - No end date (infinite recurrence)
    - Cannot edit the series (only individual instances via overrides)
    """

    recurrence_pattern = models.CharField(
        max_length=20,
        choices=RecurrencePattern.choices,
        default=RecurrencePattern.WEEKLY
    )
    recurrence_value = models.IntegerField(
        choices=Weekday.choices,
        help_text="Day of week (0=Monday, 6=Sunday)"
    )

    class Meta:
        db_table = 'recurring_sessions'
        ordering = ['start_date', 'start_time']
        verbose_name = 'Recurring Session'
        verbose_name_plural = 'Recurring Sessions'
        indexes = [
            models.Index(fields=['recurrence_pattern', 'recurrence_value'], name='recurring_pattern_idx'),
            models.Index(fields=['start_date'], name='recurring_start_idx'),
        ]
        constraints = [
            get_datetime_range_constraint('recurring'),
            get_weekday_range_constraint(),
        ]

    def __str__(self):
        day_name = Weekday(self.recurrence_value).label
        return f"{self.title} - Every {day_name}"

    def __repr__(self):
        return (
            f"<RecurringSession(id={self.id}, title='{self.title}', "
            f"pattern='{self.recurrence_pattern}', value={self.recurrence_value}, "
            f"start={self.start_date} {self.start_time})>"
        )


class RecurringOverride(SessionFieldsMixin, SessionPropertiesMixin, TimestampMixin):
    """
    Override for specific occurrence of recurring session.
    - Two types: 'cancelled' or 'modified'
    - Participants can differ from parent session
    """

    recurring_session = models.ForeignKey(
        RecurringSession,
        on_delete=models.CASCADE,
        related_name='overrides'
    )
    occurrence_date = models.DateField(
        db_index=True,
        help_text="Original date this occurrence would have happened (immutable)"
    )
    override_type = models.CharField(
        max_length=20,
        choices=OverrideType.choices
    )

    class Meta:
        db_table = 'recurring_overrides'
        unique_together = ('recurring_session', 'occurrence_date')
        ordering = ['occurrence_date']
        verbose_name = 'Recurring Override'
        verbose_name_plural = 'Recurring Overrides'
        indexes = [
            models.Index(
                fields=['recurring_session', 'occurrence_date'],
                name='override_session_date_idx'
            ),
            models.Index(fields=['occurrence_date'], name='override_date_idx'),
            models.Index(fields=['override_type'], name='override_type_idx'),
        ]
        constraints = [
            get_datetime_range_constraint('override'),
        ]

    def __str__(self):
        return f"Override: {self.title} - {self.occurrence_date} ({self.override_type})"

    def __repr__(self):
        return (
            f"<RecurringOverride(id={self.id}, type='{self.override_type}', "
            f"recurring_id={self.recurring_session_id}, "
            f"occurrence={self.occurrence_date}, title='{self.title}')>"
        )
