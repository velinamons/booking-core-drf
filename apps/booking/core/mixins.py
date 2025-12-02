from django.db import models
from rest_framework import serializers
from django.contrib.postgres.fields import ArrayField
from datetime import datetime
from .constants import MAX_TITLE_LENGTH


class TimestampMixin(models.Model):
    """Abstract mixin for created_at/updated_at timestamps"""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SessionFieldsMixin(models.Model):
    """
    Abstract mixin with ALL session fields.
    """
    title = models.CharField(max_length=MAX_TITLE_LENGTH)
    notes = models.TextField(blank=True, default='')

    participants = ArrayField(
        models.EmailField(),
        default=list,
        blank=True,
        help_text="List of participant email addresses"
    )

    start_date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_date = models.DateField()
    end_time = models.TimeField()

    class Meta:
        abstract = True


class SessionPropertiesMixin(models.Model):
    """
    Abstract mixin with computed properties for sessions.

    Requires: start_date, start_time, end_date, end_time fields
    """

    @property
    def duration_minutes(self) -> int:
        """Calculate session duration in minutes"""
        start_dt = datetime.combine(self.start_date, self.start_time)
        end_dt = datetime.combine(self.end_date, self.end_time)
        return int((end_dt - start_dt).total_seconds() / 60)

    @property
    def duration_hours(self) -> float:
        """Calculate session duration in hours"""
        return round(self.duration_minutes / 60, 2)

    class Meta:
        abstract = True


class SessionMixin(SessionFieldsMixin, SessionPropertiesMixin):
    """
    Complete session mixin combining fields and properties.
    Use this for OneTimeSession and RecurringSession base classes.
    """

    class Meta:
        abstract = True


class DateTimeRangeValidatorMixin:
    """Mixin for validating date/time ranges"""

    def validate_datetime_range(self, data):
        """Validate that end datetime is after start datetime"""
        start_date = data.get('start_date')
        start_time = data.get('start_time')
        end_date = data.get('end_date')
        end_time = data.get('end_time')

        if all([start_date, start_time, end_date, end_time]):
            start_dt = datetime.combine(start_date, start_time)
            end_dt = datetime.combine(end_date, end_time)

            if end_dt <= start_dt:
                raise serializers.ValidationError(
                    "End datetime must be after start datetime"
                )

        return data
