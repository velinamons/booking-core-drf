from rest_framework import serializers
from .core.mixins import DateTimeRangeValidatorMixin
from .core.enums import RecurrencePattern, OverrideType
from .models import OneTimeSession, RecurringSession, RecurringOverride


class OneTimeSessionSerializer(DateTimeRangeValidatorMixin, serializers.ModelSerializer):
    """Serializer for one-time sessions (create, retrieve, list)"""

    class Meta:
        model = OneTimeSession
        fields = [
            'id', 'title', 'notes', 'participants',
            'start_date', 'start_time', 'end_date', 'end_time',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate(self, data):
        """Validate datetime range"""
        return self.validate_datetime_range(data)


class OneTimeSessionUpdateSerializer(DateTimeRangeValidatorMixin, serializers.ModelSerializer):
    """
    Serializer for partial updates of one-time sessions.
    Properly handles partial updates by merging with existing instance data.
    """

    class Meta:
        model = OneTimeSession
        fields = [
            'title', 'notes', 'participants',
            'start_date', 'start_time', 'end_date', 'end_time'
        ]
        extra_kwargs = {
            'title': {'required': False},
            'notes': {'required': False},
            'participants': {'required': False},
            'start_date': {'required': False},
            'start_time': {'required': False},
            'end_date': {'required': False},
            'end_time': {'required': False},
        }

    def validate(self, data):
        """
        Validate by MERGING provided data with existing instance.
        """
        if self.instance:
            merged_data = {
                'start_date': data.get('start_date', self.instance.start_date),
                'start_time': data.get('start_time', self.instance.start_time),
                'end_date': data.get('end_date', self.instance.end_date),
                'end_time': data.get('end_time', self.instance.end_time),
            }
            self.validate_datetime_range(merged_data)

        return data


class RecurringSessionSerializer(DateTimeRangeValidatorMixin, serializers.ModelSerializer):
    """Serializer for recurring sessions"""

    recurrence_pattern = serializers.ChoiceField(
        choices=RecurrencePattern.choices,
        default=RecurrencePattern.WEEKLY
    )

    class Meta:
        model = RecurringSession
        fields = [
            'id', 'title', 'notes', 'participants',
            'start_date', 'start_time', 'end_date', 'end_time',
            'recurrence_pattern', 'recurrence_value',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'recurrence_value', 'created_at', 'updated_at']

    def validate(self, data):
        """Validate datetime range"""
        return self.validate_datetime_range(data)

    def create(self, validated_data):
        """Auto-calculate recurrence_value from start_date"""
        validated_data['recurrence_value'] = validated_data['start_date'].weekday()
        return super().create(validated_data)


class OverrideCancelSerializer(serializers.Serializer):
    """Serializer for cancelling a recurring instance"""
    occurrence_date = serializers.DateField(
        help_text="Date of the recurring instance to cancel"
    )


class OverrideModifySerializer(DateTimeRangeValidatorMixin, serializers.Serializer):
    """
    Serializer for modifying a recurring instance.
    This creates a complete copy of the session with modifications.
    """
    occurrence_date = serializers.DateField(
        help_text="Date of the recurring instance to modify"
    )

    # ALL session fields (FULL DUPLICATION)
    title = serializers.CharField(max_length=255)
    notes = serializers.CharField(
        allow_blank=True,
        default='',
        required=False
    )
    participants = serializers.ListField(
        child=serializers.EmailField(),
        default=list,
        required=False
    )
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()
    end_date = serializers.DateField(
        required=False,
        help_text="Only needed if session becomes overnight (different from occurrence_date)"
    )

    def validate(self, data):
        """Validate datetime range"""
        occurrence_date = data['occurrence_date']
        start_time = data['start_time']
        end_time = data['end_time']
        end_date = data.get('end_date', occurrence_date)

        # Set start_date for validation
        data_with_dates = {
            'start_date': occurrence_date,
            'start_time': start_time,
            'end_date': end_date,
            'end_time': end_time,
        }

        self.validate_datetime_range(data_with_dates)
        return data


class OverrideResponseSerializer(serializers.ModelSerializer):
    """Serializer for override responses"""

    override_type = serializers.ChoiceField(
        choices=OverrideType.choices,
        read_only=True
    )

    class Meta:
        model = RecurringOverride
        fields = [
            'id', 'recurring_session_id', 'occurrence_date', 'override_type',
            'title', 'notes', 'participants',
            'start_date', 'start_time', 'end_date', 'end_time',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CalendarSessionSerializer(serializers.Serializer):
    """
    Unified response for calendar view.
    Represents both one-time sessions and recurring instances.
    """
    session_type = serializers.ChoiceField(
        choices=['one_time', 'recurring'],
        help_text="Type of session"
    )

    # Common fields
    title = serializers.CharField()
    notes = serializers.CharField(allow_blank=True)
    participants = serializers.ListField(child=serializers.EmailField())
    start_date = serializers.DateField()
    start_time = serializers.TimeField()
    end_date = serializers.DateField()
    end_time = serializers.TimeField()

    # Type-specific identifiers
    id = serializers.IntegerField(
        allow_null=True,
        help_text="Session ID (only for one_time, null for recurring)"
    )
    recurring_session_id = serializers.IntegerField(
        allow_null=True,
        help_text="Parent recurring session ID (only for recurring)"
    )
    occurrence_date = serializers.DateField(
        allow_null=True,
        help_text="Original occurrence date (only for recurring instances)"
    )
    is_modified = serializers.BooleanField(
        default=False,
        help_text="Whether recurring instance has overrides"
    )
