from django.contrib import admin
from .models import OneTimeSession, RecurringSession, RecurringOverride
from .core.enums import Weekday


@admin.register(OneTimeSession)
class OneTimeSessionAdmin(admin.ModelAdmin):
    """Admin for one-time sessions"""

    list_display = [
        'id', 'title', 'start_datetime_display', 'end_datetime_display',
        'participants_count', 'created_at'
    ]
    list_filter = ['start_date', 'created_at']
    search_fields = ['title', 'notes']
    date_hierarchy = 'start_date'
    ordering = ['-start_date', '-start_time']

    fieldsets = (
        ('Session Details', {
            'fields': ('title', 'notes', 'participants')
        }),
        ('Date & Time', {
            'fields': (
                ('start_date', 'start_time'),
                ('end_date', 'end_time')
            )
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    readonly_fields = ['created_at', 'updated_at']

    def start_datetime_display(self, obj):
        return f"{obj.start_date} {obj.start_time}"

    start_datetime_display.short_description = 'Start'

    def end_datetime_display(self, obj):
        return f"{obj.end_date} {obj.end_time}"

    end_datetime_display.short_description = 'End'

    def participants_count(self, obj):
        return len(obj.participants)

    participants_count.short_description = 'Participants'


@admin.register(RecurringSession)
class RecurringSessionAdmin(admin.ModelAdmin):
    """Admin for recurring sessions"""

    list_display = [
        'id', 'title', 'recurrence_display', 'time_range_display',
        'participants_count', 'overrides_count', 'created_at'
    ]
    list_filter = ['recurrence_pattern', 'recurrence_value', 'created_at']
    search_fields = ['title', 'notes']
    ordering = ['recurrence_value', 'start_time']

    fieldsets = (
        ('Session Details', {
            'fields': ('title', 'notes', 'participants')
        }),
        ('Recurrence', {
            'fields': ('recurrence_pattern', 'recurrence_value'),
            'description': 'recurrence_value is auto-calculated from start_date'
        }),
        ('Template Time', {
            'fields': (
                ('start_date', 'start_time'),
                ('end_date', 'end_time')
            )
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    readonly_fields = ['recurrence_value', 'created_at', 'updated_at']

    def recurrence_display(self, obj):
        day_name = Weekday(obj.recurrence_value).label
        return f"{obj.recurrence_pattern.title()} - Every {day_name}"

    recurrence_display.short_description = 'Recurrence'

    def time_range_display(self, obj):
        return f"{obj.start_time} - {obj.end_time}"

    time_range_display.short_description = 'Time'

    def participants_count(self, obj):
        return len(obj.participants)

    participants_count.short_description = 'Participants'

    def overrides_count(self, obj):
        return obj.overrides.count()

    overrides_count.short_description = 'Overrides'


@admin.register(RecurringOverride)
class RecurringOverrideAdmin(admin.ModelAdmin):
    """Admin for recurring overrides"""

    list_display = [
        'id', 'recurring_session', 'occurrence_date',
        'override_type', 'title', 'time_range_display'
    ]
    list_filter = ['override_type', 'occurrence_date', 'created_at']
    search_fields = ['title', 'recurring_session__title']
    date_hierarchy = 'occurrence_date'
    ordering = ['-occurrence_date']

    fieldsets = (
        ('Override Info', {
            'fields': ('recurring_session', 'occurrence_date', 'override_type')
        }),
        ('Session Details', {
            'fields': ('title', 'notes', 'participants')
        }),
        ('Date & Time', {
            'fields': (
                ('start_date', 'start_time'),
                ('end_date', 'end_time')
            )
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    readonly_fields = ['created_at', 'updated_at']

    def time_range_display(self, obj):
        return f"{obj.start_time} - {obj.end_time}"

    time_range_display.short_description = 'Time'


admin.site.site_header = 'Calendar Sessions Administration'
admin.site.site_title = 'Calendar Sessions Admin'
admin.site.index_title = 'Manage Sessions'
