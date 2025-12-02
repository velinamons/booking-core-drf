from django.db import models
from .constants import DATETIME_RANGE_ERROR


def get_datetime_range_constraint(name_prefix: str) -> models.CheckConstraint:
    """
    Returns a CheckConstraint that validates end datetime is after start datetime.

    Args:
        name_prefix: Prefix for constraint name (e.g., 'onetime', 'recurring', 'override')

    Returns:
        CheckConstraint for datetime validation

    Usage:
        class MyModel(models.Model):
            class Meta:
                constraints = [
                    get_datetime_range_constraint('mymodel'),
                ]
    """
    return models.CheckConstraint(
        condition=(  # ✅ Changed from check= to condition=
                models.Q(start_date__lt=models.F('end_date')) |
                models.Q(
                    start_date=models.F('end_date'),
                    start_time__lt=models.F('end_time')
                )
        ),
        name=f'{name_prefix}_valid_datetime_range',
        violation_error_message=DATETIME_RANGE_ERROR
    )


def get_weekday_range_constraint(
        pattern_field: str = 'recurrence_pattern',
        value_field: str = 'recurrence_value',
        name_prefix: str = 'recurring'
) -> models.CheckConstraint:
    """
    Returns a CheckConstraint that validates recurrence_value is 0-6 for weekly pattern.

    Args:
        pattern_field: Name of pattern field (default: 'recurrence_pattern')
        value_field: Name of value field (default: 'recurrence_value')
        name_prefix: Prefix for constraint name (default: 'recurring')

    Returns:
        CheckConstraint for weekday validation
    """
    # Use ~Q() to negate instead of __ne which doesn't exist
    return models.CheckConstraint(
        condition=~models.Q(**{pattern_field: 'weekly'}) | models.Q(
            **{
                f'{value_field}__gte': 0,
                f'{value_field}__lte': 6
            }
        ),
        name=f'{name_prefix}_valid_weekday',
        violation_error_message='Weekday must be 0-6 (0=Monday, 6=Sunday)'
    )
