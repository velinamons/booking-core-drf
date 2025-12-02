from django.db import models


class RecurrencePattern(models.TextChoices):
    """Recurrence pattern choices"""
    WEEKLY = 'weekly', 'Weekly'


class OverrideType(models.TextChoices):
    """Override type choices"""
    CANCELLED = 'cancelled', 'Cancelled'
    MODIFIED = 'modified', 'Modified'


class Weekday(models.IntegerChoices):
    """Weekday constants (0=Monday, 6=Sunday)"""
    MONDAY = 0, 'Monday'
    TUESDAY = 1, 'Tuesday'
    WEDNESDAY = 2, 'Wednesday'
    THURSDAY = 3, 'Thursday'
    FRIDAY = 4, 'Friday'
    SATURDAY = 5, 'Saturday'
    SUNDAY = 6, 'Sunday'
