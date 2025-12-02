from datetime import date, time, timedelta
from django.test import TestCase, TransactionTestCase
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from apps.booking.models import OneTimeSession, RecurringSession, RecurringOverride
from apps.booking.services import CalendarService
from apps.booking.core.enums import OverrideType, Weekday


class OneTimeSessionModelTests(TestCase):
    """Tests for OneTimeSession model"""

    def setUp(self):
        self.session = OneTimeSession.objects.create(
            title="Team Meeting",
            notes="Discuss Q4 goals",
            participants=["user1@example.com", "user2@example.com"],
            start_date=date(2024, 12, 10),
            start_time=time(14, 0),
            end_date=date(2024, 12, 10),
            end_time=time(15, 0),
        )

    def test_session_creation(self):
        """Test that session is created correctly"""
        self.assertEqual(self.session.title, "Team Meeting")
        self.assertEqual(len(self.session.participants), 2)

    def test_duration_minutes(self):
        """Test duration calculation in minutes"""
        self.assertEqual(self.session.duration_minutes, 60)

    def test_duration_hours(self):
        """Test duration calculation in hours"""
        self.assertEqual(self.session.duration_hours, 1.0)

    def test_str_representation(self):
        """Test string representation"""
        expected = "Team Meeting - 2024-12-10 14:00:00"
        self.assertEqual(str(self.session), expected)


class RecurringSessionModelTests(TestCase):
    """Tests for RecurringSession model"""

    def setUp(self):
        # Monday session
        self.session = RecurringSession.objects.create(
            title="Weekly Standup",
            notes="Every Monday",
            participants=["team@example.com"],
            start_date=date(2024, 12, 9),  # Monday
            start_time=time(9, 0),
            end_date=date(2024, 12, 9),
            end_time=time(9, 30),
            recurrence_value=0,  # Monday
        )

    def test_recurring_session_creation(self):
        """Test that recurring session is created correctly"""
        self.assertEqual(self.session.title, "Weekly Standup")
        self.assertEqual(self.session.recurrence_value, Weekday.MONDAY)

    def test_str_representation(self):
        """Test string representation"""
        expected = "Weekly Standup - Every Monday"
        self.assertEqual(str(self.session), expected)


class RecurringOverrideModelTests(TestCase):
    """Tests for RecurringOverride model"""

    def setUp(self):
        self.recurring_session = RecurringSession.objects.create(
            title="Weekly Standup",
            notes="Every Monday",
            participants=["team@example.com"],
            start_date=date(2024, 12, 9),
            start_time=time(9, 0),
            end_date=date(2024, 12, 9),
            end_time=time(9, 30),
            recurrence_value=0,
        )

        self.override = RecurringOverride.objects.create(
            recurring_session=self.recurring_session,
            occurrence_date=date(2024, 12, 16),
            override_type=OverrideType.MODIFIED,
            title="Extended Standup",
            notes="Extended for sprint planning",
            participants=["team@example.com"],
            start_date=date(2024, 12, 16),
            start_time=time(9, 0),
            end_date=date(2024, 12, 16),
            end_time=time(10, 0),  # Extended by 30 minutes
        )

    def test_override_creation(self):
        """Test that override is created correctly"""
        self.assertEqual(self.override.title, "Extended Standup")
        self.assertEqual(self.override.override_type, OverrideType.MODIFIED)

    def test_unique_constraint(self):
        """Test that duplicate overrides are prevented"""
        from django.db import IntegrityError

        with self.assertRaises(IntegrityError):
            RecurringOverride.objects.create(
                recurring_session=self.recurring_session,
                occurrence_date=date(2024, 12, 16),  # Same date
                override_type=OverrideType.CANCELLED,
                title="Test",
                notes="",
                participants=[],
                start_date=date(2024, 12, 16),
                start_time=time(9, 0),
                end_date=date(2024, 12, 16),
                end_time=time(9, 30),
            )


class CalendarServiceTests(TestCase):
    """Tests for CalendarService"""

    def setUp(self):
        # Create recurring session (Mondays)
        self.recurring_session = RecurringSession.objects.create(
            title="Weekly Standup",
            notes="Every Monday",
            participants=["team@example.com"],
            start_date=date(2024, 12, 2),  # Monday
            start_time=time(9, 0),
            end_date=date(2024, 12, 2),
            end_time=time(9, 30),
            recurrence_value=0,  # Monday
        )

        # Create one-time session
        self.one_time_session = OneTimeSession.objects.create(
            title="Client Meeting",
            notes="Quarterly review",
            participants=["client@example.com"],
            start_date=date(2024, 12, 5),
            start_time=time(14, 0),
            end_date=date(2024, 12, 5),
            end_time=time(15, 0),
        )

    def test_generate_recurring_instances(self):
        """Test generating recurring instances"""
        instances = CalendarService.generate_recurring_instances(
            self.recurring_session,
            date(2024, 12, 1),
            date(2024, 12, 31)
        )

        # December 2024 has 5 Mondays (2, 9, 16, 23, 30)
        self.assertEqual(len(instances), 5)
        self.assertEqual(instances[0]['occurrence_date'], date(2024, 12, 2))
        self.assertEqual(instances[4]['occurrence_date'], date(2024, 12, 30))

    def test_generate_recurring_instances_with_cancellation(self):
        """Test generating instances with a cancellation override"""
        # Cancel Dec 16
        RecurringOverride.objects.create(
            recurring_session=self.recurring_session,
            occurrence_date=date(2024, 12, 16),
            override_type=OverrideType.CANCELLED,
            title=self.recurring_session.title,
            notes=self.recurring_session.notes,
            participants=self.recurring_session.participants,
            start_date=date(2024, 12, 16),
            start_time=self.recurring_session.start_time,
            end_date=date(2024, 12, 16),
            end_time=self.recurring_session.end_time,
        )

        instances = CalendarService.generate_recurring_instances(
            self.recurring_session,
            date(2024, 12, 1),
            date(2024, 12, 31)
        )

        # Should have 4 instances (Dec 16 cancelled)
        self.assertEqual(len(instances), 4)
        occurrence_dates = [inst['occurrence_date'] for inst in instances]
        self.assertNotIn(date(2024, 12, 16), occurrence_dates)

    def test_generate_recurring_instances_with_modification(self):
        """Test generating instances with a modification override"""
        # Modify Dec 16
        RecurringOverride.objects.create(
            recurring_session=self.recurring_session,
            occurrence_date=date(2024, 12, 16),
            override_type=OverrideType.MODIFIED,
            title="Extended Standup",
            notes="Sprint planning",
            participants=["team@example.com"],
            start_date=date(2024, 12, 16),
            start_time=time(9, 0),
            end_date=date(2024, 12, 16),
            end_time=time(10, 0),  # Extended
        )

        instances = CalendarService.generate_recurring_instances(
            self.recurring_session,
            date(2024, 12, 1),
            date(2024, 12, 31)
        )

        # Should have 5 instances, with Dec 16 modified
        self.assertEqual(len(instances), 5)

        # Find Dec 16 instance
        dec_16_instance = next(
            inst for inst in instances
            if inst['occurrence_date'] == date(2024, 12, 16)
        )

        self.assertEqual(dec_16_instance['title'], "Extended Standup")
        self.assertEqual(dec_16_instance['end_time'], time(10, 0))
        self.assertTrue(dec_16_instance['is_modified'])

    def test_get_calendar_sessions(self):
        """Test getting all sessions for a date range"""
        sessions = CalendarService.get_calendar_sessions(
            date(2024, 12, 1),
            date(2024, 12, 31)
        )

        # Should have 5 recurring + 1 one-time = 6 sessions
        self.assertEqual(len(sessions), 6)

        # Check one-time session is included
        one_time = next(
            s for s in sessions
            if s['session_type'] == 'one_time'
        )
        self.assertEqual(one_time['title'], "Client Meeting")


class OneTimeSessionAPITests(TransactionTestCase):
    """API tests for one-time sessions"""

    def setUp(self):
        """Create API client and test data"""
        self.client = APIClient()

    def test_create_one_time_session(self):
        """Test creating a one-time session via API"""
        url = '/api/v1/one-time-sessions/'
        data = {
            'title': 'Team Meeting',
            'notes': 'Discuss goals',
            'participants': ['user1@example.com'],
            'start_date': '2024-12-10',
            'start_time': '14:00:00',
            'end_date': '2024-12-10',
            'end_time': '15:00:00',
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'Team Meeting')

    def test_list_one_time_sessions(self):
        """Test listing one-time sessions"""
        OneTimeSession.objects.create(
            title="Meeting 1",
            notes="",
            participants=[],
            start_date=date(2024, 12, 10),
            start_time=time(14, 0),
            end_date=date(2024, 12, 10),
            end_time=time(15, 0),
        )

        url = '/api/v1/one-time-sessions/'
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Response is paginated, so check 'results' key
        self.assertEqual(len(response.data['results']), 1)

    def test_update_one_time_session(self):
        """Test updating a one-time session"""
        session = OneTimeSession.objects.create(
            title="Old Title",
            notes="",
            participants=[],
            start_date=date(2024, 12, 10),
            start_time=time(14, 0),
            end_date=date(2024, 12, 10),
            end_time=time(15, 0),
        )

        url = f'/api/v1/one-time-sessions/{session.id}/'
        data = {'title': 'New Title'}

        response = self.client.patch(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'New Title')

    def test_delete_one_time_session(self):
        """Test deleting a one-time session"""
        session = OneTimeSession.objects.create(
            title="To Delete",
            notes="",
            participants=[],
            start_date=date(2024, 12, 10),
            start_time=time(14, 0),
            end_date=date(2024, 12, 10),
            end_time=time(15, 0),
        )

        url = f'/api/v1/one-time-sessions/{session.id}/'
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(OneTimeSession.objects.count(), 0)

    def test_invalid_datetime_range(self):
        """Test that invalid datetime range is rejected"""
        url = '/api/v1/one-time-sessions/'
        data = {
            'title': 'Invalid Session',
            'notes': '',
            'participants': [],
            'start_date': '2024-12-10',
            'start_time': '15:00:00',
            'end_date': '2024-12-10',
            'end_time': '14:00:00',  # Before start time
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class RecurringSessionAPITests(TransactionTestCase):
    """API tests for recurring sessions"""

    def setUp(self):
        """Create API client and test data"""
        self.client = APIClient()

    def test_create_recurring_session(self):
        """Test creating a recurring session via API"""
        url = '/api/v1/recurring-sessions/'
        data = {
            'title': 'Weekly Standup',
            'notes': 'Every Monday',
            'participants': ['team@example.com'],
            'start_date': '2024-12-02',  # Monday
            'start_time': '09:00:00',
            'end_date': '2024-12-02',
            'end_time': '09:30:00',
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['recurrence_value'], 0)  # Monday

    def test_cancel_occurrence(self):
        """Test cancelling a recurring occurrence"""
        session = RecurringSession.objects.create(
            title="Weekly Standup",
            notes="",
            participants=[],
            start_date=date(2024, 12, 2),
            start_time=time(9, 0),
            end_date=date(2024, 12, 2),
            end_time=time(9, 30),
            recurrence_value=0,
        )

        url = f'/api/v1/recurring-sessions/{session.id}/cancel-occurrence/'
        data = {'occurrence_date': '2024-12-16'}

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['override_type'], 'cancelled')

    def test_modify_occurrence(self):
        """Test modifying a recurring occurrence"""
        session = RecurringSession.objects.create(
            title="Weekly Standup",
            notes="",
            participants=[],
            start_date=date(2024, 12, 2),
            start_time=time(9, 0),
            end_date=date(2024, 12, 2),
            end_time=time(9, 30),
            recurrence_value=0,
        )

        url = f'/api/v1/recurring-sessions/{session.id}/modify-occurrence/'
        data = {
            'occurrence_date': '2024-12-16',
            'title': 'Extended Standup',
            'notes': 'Sprint planning',
            'participants': ['team@example.com'],
            'start_time': '09:00:00',
            'end_time': '10:00:00',
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'Extended Standup')
        self.assertEqual(response.data['override_type'], 'modified')

    def test_update_modified_occurrence(self):
        """Test updating an existing modified occurrence"""
        session = RecurringSession.objects.create(
            title="Weekly Standup",
            notes="",
            participants=[],
            start_date=date(2024, 12, 2),
            start_time=time(9, 0),
            end_date=date(2024, 12, 2),
            end_time=time(9, 30),
            recurrence_value=0,
        )

        # Create initial modification
        url = f'/api/v1/recurring-sessions/{session.id}/modify-occurrence/'
        data = {
            'occurrence_date': '2024-12-16',
            'title': 'First Title',
            'start_time': '09:00:00',
            'end_time': '10:00:00',
        }
        response1 = self.client.post(url, data, format='json')
        self.assertEqual(response1.status_code, status.HTTP_201_CREATED)

        # Update the modification
        data['title'] = 'Updated Title'
        response2 = self.client.post(url, data, format='json')
        self.assertEqual(response2.status_code, status.HTTP_200_OK)
        self.assertEqual(response2.data['title'], 'Updated Title')

        # Verify only one override exists
        self.assertEqual(RecurringOverride.objects.count(), 1)

    def test_cannot_modify_cancelled_occurrence(self):
        """Test that cancelled occurrences cannot be modified"""
        session = RecurringSession.objects.create(
            title="Weekly Standup",
            notes="",
            participants=[],
            start_date=date(2024, 12, 2),
            start_time=time(9, 0),
            end_date=date(2024, 12, 2),
            end_time=time(9, 30),
            recurrence_value=0,
        )

        # Cancel the occurrence
        cancel_url = f'/api/v1/recurring-sessions/{session.id}/cancel-occurrence/'
        self.client.post(cancel_url, {'occurrence_date': '2024-12-16'}, format='json')

        # Try to modify it
        modify_url = f'/api/v1/recurring-sessions/{session.id}/modify-occurrence/'
        data = {
            'occurrence_date': '2024-12-16',
            'title': 'Should Fail',
            'start_time': '09:00:00',
            'end_time': '10:00:00',
        }

        response = self.client.post(modify_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('cancelled', response.data['detail'].lower())

    def test_delete_occurrence(self):
        """Test deleting an override"""
        session = RecurringSession.objects.create(
            title="Weekly Standup",
            notes="",
            participants=[],
            start_date=date(2024, 12, 2),
            start_time=time(9, 0),
            end_date=date(2024, 12, 2),
            end_time=time(9, 30),
            recurrence_value=0,
        )

        # Cancel an occurrence
        cancel_url = f'/api/v1/recurring-sessions/{session.id}/cancel-occurrence/'
        self.client.post(cancel_url, {'occurrence_date': '2024-12-16'}, format='json')

        # Delete the override
        delete_url = f'/api/v1/recurring-sessions/{session.id}/delete-occurrence/'
        response = self.client.post(delete_url, {'occurrence_date': '2024-12-16'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(RecurringOverride.objects.count(), 0)


class CalendarViewAPITests(TransactionTestCase):
    """API tests for calendar view"""

    def setUp(self):
        self.client = APIClient()
        # Create recurring session (Mondays)
        self.recurring_session = RecurringSession.objects.create(
            title="Weekly Standup",
            notes="",
            participants=[],
            start_date=date(2024, 12, 2),
            start_time=time(9, 0),
            end_date=date(2024, 12, 2),
            end_time=time(9, 30),
            recurrence_value=0,
        )

        # Create one-time session
        self.one_time_session = OneTimeSession.objects.create(
            title="Client Meeting",
            notes="",
            participants=[],
            start_date=date(2024, 12, 5),
            start_time=time(14, 0),
            end_date=date(2024, 12, 5),
            end_time=time(15, 0),
        )

    def test_get_calendar_sessions(self):
        """Test getting calendar sessions"""
        url = '/api/v1/calendar/sessions/?start_date=2024-12-01&end_date=2024-12-31'
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # 5 Mondays in Dec 2024 + 1 one-time = 6 total
        self.assertEqual(len(response.data), 6)

    def test_calendar_with_override(self):
        """Test calendar view includes overridden sessions"""
        # Cancel Dec 16
        RecurringOverride.objects.create(
            recurring_session=self.recurring_session,
            occurrence_date=date(2024, 12, 16),
            override_type=OverrideType.CANCELLED,
            title=self.recurring_session.title,
            notes=self.recurring_session.notes,
            participants=self.recurring_session.participants,
            start_date=date(2024, 12, 16),
            start_time=self.recurring_session.start_time,
            end_date=date(2024, 12, 16),
            end_time=self.recurring_session.end_time,
        )

        url = '/api/v1/calendar/sessions/?start_date=2024-12-01&end_date=2024-12-31'
        response = self.client.get(url)

        # 4 Mondays (one cancelled) + 1 one-time = 5 total
        self.assertEqual(len(response.data), 5)

    def test_calendar_missing_dates(self):
        """Test calendar view requires date parameters"""
        url = '/api/v1/calendar/sessions/'
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_calendar_invalid_dates(self):
        """Test calendar view validates date format"""
        url = '/api/v1/calendar/sessions/?start_date=invalid&end_date=2024-12-31'
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
