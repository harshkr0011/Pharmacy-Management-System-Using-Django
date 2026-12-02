from django.urls import path
from .views import AssistantChatView, CalendarEventDetailView, CalendarEventListCreateView

urlpatterns = [
    path("assistant/chat", AssistantChatView.as_view(), name="assistant-chat"),
    path("calendar/events", CalendarEventListCreateView.as_view(), name="calendar-events"),
    path("calendar/events/<int:event_id>", CalendarEventDetailView.as_view(), name="calendar-event-detail"),
]
