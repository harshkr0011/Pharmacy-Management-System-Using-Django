from django.db import models
from apps.accounts.models import User
from apps.common.models import TimeStampedModel


class CalendarEvent(TimeStampedModel):
    """Scheduled reminder, refill, shift, audit, or delivery event on the pharmacy calendar."""

    TYPE_CHOICES = (
        ("reminder", "Reminder"),
        ("refill", "Medicine Refill"),
        ("delivery", "Supplier Delivery"),
        ("audit", "Stock Audit"),
        ("shift", "Staff Shift"),
        ("appointment", "Doctor Appointment"),
        ("general", "General"),
    )
    PRIORITY_CHOICES = (
        ("low", "Low"),
        ("normal", "Normal"),
        ("high", "High"),
    )
    VISIBILITY_CHOICES = (
        ("personal", "Personal"),
        ("team", "Team"),
    )

    title = models.CharField(max_length=255)
    event_date = models.DateField(db_index=True)
    event_time = models.CharField(max_length=20, blank=True, default="")
    event_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default="reminder")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="normal")
    visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default="personal")
    description = models.TextField(blank=True, default="")
    is_completed = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="calendar_events")

    class Meta:
        db_table = "assistant_calendarevent"
        ordering = ["event_date", "event_time", "-created_at"]

    def __str__(self):
        return f"{self.event_date} - {self.title} ({self.event_type})"
