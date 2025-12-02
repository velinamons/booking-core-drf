from datetime import date
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

from .models import OneTimeSession, RecurringSession, RecurringOverride
from .serializers import (
    OneTimeSessionSerializer,
    OneTimeSessionUpdateSerializer,
    RecurringSessionSerializer,
    OverrideCancelSerializer,
    OverrideModifySerializer,
    OverrideResponseSerializer,
    CalendarSessionSerializer,
)
from .services import CalendarService
from .core.enums import OverrideType


class OneTimeSessionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for one-time sessions.

    Supports full CRUD operations:
    - list: Get all one-time sessions
    - create: Create a new one-time session
    - retrieve: Get a specific one-time session
    - update: Full update of a one-time session
    - partial_update: Partial update of a one-time session
    - destroy: Delete a one-time session
    """
    queryset = OneTimeSession.objects.all()
    serializer_class = OneTimeSessionSerializer

    def get_serializer_class(self):
        """Use different serializer for partial updates"""
        if self.action == 'partial_update':
            return OneTimeSessionUpdateSerializer
        return OneTimeSessionSerializer


class RecurringSessionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for recurring sessions.

    Supports:
    - list: Get all recurring sessions
    - create: Create a new recurring session
    - retrieve: Get a specific recurring session
    - destroy: Delete a recurring session (cannot update series)

    Custom actions:
    - cancel_occurrence: Cancel a specific occurrence
    - modify_occurrence: Modify a specific occurrence (can update existing modified overrides)
    - delete_occurrence: Remove an override (returns occurrence to original state)
    """
    queryset = RecurringSession.objects.all()
    serializer_class = RecurringSessionSerializer
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    @extend_schema(
        request=OverrideCancelSerializer,
        responses={201: OverrideResponseSerializer},
        description="Cancel a specific occurrence of this recurring session"
    )
    @action(detail=True, methods=['post'], url_path='cancel-occurrence')
    def cancel_occurrence(self, request, pk=None):
        """Cancel a specific occurrence of the recurring session"""
        recurring_session = self.get_object()
        serializer = OverrideCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        occurrence_date = serializer.validated_data['occurrence_date']

        if RecurringOverride.objects.filter(
                recurring_session=recurring_session,
                occurrence_date=occurrence_date
        ).exists():
            return Response(
                {'detail': 'Override already exists for this occurrence'},
                status=status.HTTP_400_BAD_REQUEST
            )

        override = CalendarService.create_override(
            recurring_session=recurring_session,
            occurrence_date=occurrence_date,
            override_type=OverrideType.CANCELLED
        )

        response_serializer = OverrideResponseSerializer(override)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(
        request=OverrideModifySerializer,
        responses={
            200: OverrideResponseSerializer,
            201: OverrideResponseSerializer
        },
        description="Modify a specific occurrence of this recurring session. Can update existing modified overrides."
    )
    @action(detail=True, methods=['post'], url_path='modify-occurrence')
    def modify_occurrence(self, request, pk=None):
        """
        Modify a specific occurrence of the recurring session.
        - If no override exists: creates a new modified override (201)
        - If modified override exists: updates it (200)
        - If cancelled override exists: returns error (cannot modify cancelled)
        """
        recurring_session = self.get_object()
        serializer = OverrideModifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        occurrence_date = serializer.validated_data['occurrence_date']

        existing_override = RecurringOverride.objects.filter(
            recurring_session=recurring_session,
            occurrence_date=occurrence_date
        ).first()

        if existing_override:
            if existing_override.override_type == OverrideType.CANCELLED:
                return Response(
                    {'detail': 'Cannot modify a cancelled occurrence. Delete the cancellation first.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Update existing modified override
            existing_override.title = serializer.validated_data['title']
            existing_override.notes = serializer.validated_data.get('notes', '')
            existing_override.participants = serializer.validated_data.get('participants', [])
            existing_override.start_time = serializer.validated_data['start_time']
            existing_override.end_time = serializer.validated_data['end_time']
            existing_override.start_date = occurrence_date
            existing_override.end_date = serializer.validated_data.get('end_date', occurrence_date)
            existing_override.save()

            response_serializer = OverrideResponseSerializer(existing_override)
            return Response(response_serializer.data, status=status.HTTP_200_OK)

        # Create new modification override
        override = CalendarService.create_override(
            recurring_session=recurring_session,
            occurrence_date=occurrence_date,
            override_type=OverrideType.MODIFIED,
            title=serializer.validated_data['title'],
            notes=serializer.validated_data.get('notes', ''),
            participants=serializer.validated_data.get('participants', []),
            start_time=serializer.validated_data['start_time'],
            end_time=serializer.validated_data['end_time'],
            end_date=serializer.validated_data.get('end_date', occurrence_date),
        )

        response_serializer = OverrideResponseSerializer(override)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(
        request=OverrideCancelSerializer,
        responses={204: None},
        description="Delete an override (cancellation or modification) for a specific occurrence"
    )
    @action(detail=True, methods=['post'], url_path='delete-occurrence')
    def delete_occurrence(self, request, pk=None):
        """
        Delete an override for a specific occurrence.
        This removes the cancellation or modification, returning the occurrence to its original state.
        """
        recurring_session = self.get_object()
        serializer = OverrideCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        occurrence_date = serializer.validated_data['occurrence_date']

        try:
            override = RecurringOverride.objects.get(
                recurring_session=recurring_session,
                occurrence_date=occurrence_date
            )
            override.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except RecurringOverride.DoesNotExist:
            return Response(
                {'detail': 'No override exists for this occurrence'},
                status=status.HTTP_404_NOT_FOUND
            )


class CalendarViewSet(viewsets.ViewSet):
    """
    ViewSet for calendar view operations.

    Provides a unified view of all sessions (one-time + recurring instances)
    for a given date range.
    """

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name='start_date',
                type=OpenApiTypes.DATE,
                location=OpenApiParameter.QUERY,
                required=True,
                description='Start date (YYYY-MM-DD)'
            ),
            OpenApiParameter(
                name='end_date',
                type=OpenApiTypes.DATE,
                location=OpenApiParameter.QUERY,
                required=True,
                description='End date (YYYY-MM-DD)'
            ),
        ],
        responses={200: CalendarSessionSerializer(many=True)},
        description="Get all sessions (one-time + recurring instances) for a date range"
    )
    @action(detail=False, methods=['get'], url_path='sessions')
    def list_sessions(self, request):
        """
        Get all sessions for a date range.

        Query parameters:
        - start_date: Start date (YYYY-MM-DD)
        - end_date: End date (YYYY-MM-DD)
        """
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')

        if not start_date_str or not end_date_str:
            return Response(
                {'detail': 'Both start_date and end_date are required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            start_date = date.fromisoformat(start_date_str)
            end_date = date.fromisoformat(end_date_str)
        except ValueError:
            return Response(
                {'detail': 'Invalid date format. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if start_date > end_date:
            return Response(
                {'detail': 'start_date must be before or equal to end_date'},
                status=status.HTTP_400_BAD_REQUEST
            )

        sessions = CalendarService.get_calendar_sessions(start_date, end_date)

        serializer = CalendarSessionSerializer(sessions, many=True)
        return Response(serializer.data)
