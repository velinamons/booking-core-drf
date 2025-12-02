from datetime import date, timedelta
from typing import List, Dict, Any
from django.db.models import Q

from .models import OneTimeSession, RecurringSession, RecurringOverride
from .core.enums import OverrideType


class CalendarService:
    """Service for calendar operations including recurring instance generation"""

    @staticmethod
    def generate_recurring_instances(
            recurring_session: RecurringSession,
            start_date: date,
            end_date: date
    ) -> List[Dict[str, Any]]:
        """
        Generate recurring instances for a date range with overrides applied.

        Args:
            recurring_session: The recurring session template
            start_date: Start of date range
            end_date: End of date range (inclusive)

        Returns:
            List of session dictionaries representing instances
        """
        instances = []

        # Get all overrides for this session in the date range
        overrides = {
            override.occurrence_date: override
            for override in recurring_session.overrides.filter(
                occurrence_date__gte=start_date,
                occurrence_date__lte=end_date
            )
        }

        # Find first occurrence on or after start_date
        current_date = start_date
        weekday_target = recurring_session.recurrence_value

        # Advance to first matching weekday
        days_ahead = (weekday_target - current_date.weekday()) % 7
        if days_ahead == 0 and current_date < recurring_session.start_date:
            days_ahead = 7
        current_date = current_date + timedelta(days=days_ahead)

        # Ensure we don't start before the recurring session's start_date
        if current_date < recurring_session.start_date:
            days_to_add = ((recurring_session.start_date - current_date).days // 7 + 1) * 7
            current_date = current_date + timedelta(days=days_to_add)

        # Generate instances
        while current_date <= end_date:
            if current_date >= recurring_session.start_date:
                override = overrides.get(current_date)

                if override:
                    # Apply override
                    if override.override_type == OverrideType.CANCELLED:
                        # Skip cancelled instances
                        pass
                    else:  # MODIFIED
                        instances.append({
                            'session_type': 'recurring',
                            'id': None,
                            'recurring_session_id': recurring_session.id,
                            'occurrence_date': current_date,
                            'is_modified': True,
                            'title': override.title,
                            'notes': override.notes,
                            'participants': override.participants,
                            'start_date': override.start_date,
                            'start_time': override.start_time,
                            'end_date': override.end_date,
                            'end_time': override.end_time,
                        })
                else:
                    # No override - use template
                    instances.append({
                        'session_type': 'recurring',
                        'id': None,
                        'recurring_session_id': recurring_session.id,
                        'occurrence_date': current_date,
                        'is_modified': False,
                        'title': recurring_session.title,
                        'notes': recurring_session.notes,
                        'participants': recurring_session.participants,
                        'start_date': current_date,
                        'start_time': recurring_session.start_time,
                        'end_date': current_date if recurring_session.start_date == recurring_session.end_date else current_date + timedelta(
                            days=1),
                        'end_time': recurring_session.end_time,
                    })

            # Move to next week
            current_date += timedelta(days=7)

        return instances

    @staticmethod
    def get_calendar_sessions(
            start_date: date,
            end_date: date
    ) -> List[Dict[str, Any]]:
        """
        Get all sessions (one-time + recurring instances) for a date range.

        Args:
            start_date: Start of date range
            end_date: End of date range (inclusive)

        Returns:
            List of all sessions in the date range
        """
        sessions = []

        # Get one-time sessions
        one_time_sessions = OneTimeSession.objects.filter(
            Q(start_date__lte=end_date, end_date__gte=start_date)
        ).order_by('start_date', 'start_time')

        for session in one_time_sessions:
            sessions.append({
                'session_type': 'one_time',
                'id': session.id,
                'recurring_session_id': None,
                'occurrence_date': None,
                'is_modified': False,
                'title': session.title,
                'notes': session.notes,
                'participants': session.participants,
                'start_date': session.start_date,
                'start_time': session.start_time,
                'end_date': session.end_date,
                'end_time': session.end_time,
            })

        # Get recurring sessions and generate instances
        recurring_sessions = RecurringSession.objects.filter(
            start_date__lte=end_date
        )

        for recurring_session in recurring_sessions:
            instances = CalendarService.generate_recurring_instances(
                recurring_session,
                start_date,
                end_date
            )
            sessions.extend(instances)

        # Sort by start datetime
        sessions.sort(key=lambda x: (x['start_date'], x['start_time']))

        return sessions

    @staticmethod
    def create_override(
            recurring_session: RecurringSession,
            occurrence_date: date,
            override_type: str,
            **override_data
    ) -> RecurringOverride:
        """
        Create an override for a recurring session instance.

        Args:
            recurring_session: The parent recurring session
            occurrence_date: Date of the occurrence to override
            override_type: 'cancelled' or 'modified'
            **override_data: Additional data for modified overrides

        Returns:
            Created RecurringOverride instance
        """
        if override_type == OverrideType.CANCELLED:
            # For cancellations, copy all fields from parent
            override = RecurringOverride.objects.create(
                recurring_session=recurring_session,
                occurrence_date=occurrence_date,
                override_type=override_type,
                title=recurring_session.title,
                notes=recurring_session.notes,
                participants=recurring_session.participants,
                start_date=occurrence_date,
                start_time=recurring_session.start_time,
                end_date=occurrence_date if recurring_session.start_date == recurring_session.end_date else occurrence_date + timedelta(
                    days=1),
                end_time=recurring_session.end_time,
            )
        else:  # MODIFIED
            # Use provided override data
            end_date = override_data.get('end_date', occurrence_date)
            override = RecurringOverride.objects.create(
                recurring_session=recurring_session,
                occurrence_date=occurrence_date,
                override_type=override_type,
                title=override_data['title'],
                notes=override_data.get('notes', ''),
                participants=override_data.get('participants', []),
                start_date=occurrence_date,
                start_time=override_data['start_time'],
                end_date=end_date,
                end_time=override_data['end_time'],
            )

        return override
