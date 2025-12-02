from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    OneTimeSessionViewSet,
    RecurringSessionViewSet,
    CalendarViewSet,
)

router = DefaultRouter()
router.register(r'one-time-sessions', OneTimeSessionViewSet, basename='onetimesession')
router.register(r'recurring-sessions', RecurringSessionViewSet, basename='recurringsession')
router.register(r'calendar', CalendarViewSet, basename='calendar')

urlpatterns = [
    path('', include(router.urls)),
]