from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAuthenticatedAnyRole
from apps.auditing.services import log_audit
from apps.common.utils import oid

from .models import CalendarEvent
from .serializers import CalendarEventSerializer
from .services import generate_chat_reply, get_calendar_events_for_user


class AssistantChatView(APIView):
    """AI Chatbot endpoint grounded in live pharmacy data and calendar reminders."""

    permission_classes = [IsAuthenticatedAnyRole]

    def post(self, request):
        message = request.data.get("message")
        if not isinstance(message, str) or not message.strip():
            return Response(
                {"success": False, "message": "Message is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = generate_chat_reply(request.user, message.strip())
        return Response({"success": True, **result}, status=status.HTTP_200_OK)


class CalendarEventListCreateView(APIView):
    """List combined custom + system calendar events for a month, or create a custom event."""

    permission_classes = [IsAuthenticatedAnyRole]

    def get(self, request):
        month_param = request.query_params.get("month")
        payload = get_calendar_events_for_user(request.user, month_param=month_param)
        return Response({"success": True, **payload}, status=status.HTTP_200_OK)

    def post(self, request):
        title = request.data.get("title")
        raw_date = request.data.get("date")
        if not isinstance(title, str) or not title.strip():
            return Response(
                {"success": False, "message": "Event title is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        parsed_date = parse_date(str(raw_date or "").strip())
        if parsed_date is None:
            return Response(
                {"success": False, "message": "Valid date (YYYY-MM-DD) is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        valid_types = {choice[0] for choice in CalendarEvent.TYPE_CHOICES}
        event_type = request.data.get("eventType", "reminder")
        if event_type not in valid_types:
            event_type = "reminder"

        valid_priorities = {choice[0] for choice in CalendarEvent.PRIORITY_CHOICES}
        priority = request.data.get("priority", "normal")
        if priority not in valid_priorities:
            priority = "normal"

        requested_visibility = request.data.get("visibility", "personal")
        visibility = (
            "team"
            if requested_visibility == "team" and request.user.role in ("admin", "staff")
            else "personal"
        )

        event = CalendarEvent.objects.create(
            title=title.strip(),
            event_date=parsed_date,
            event_time=str(request.data.get("time") or "").strip()[:20],
            event_type=event_type,
            priority=priority,
            visibility=visibility,
            description=str(request.data.get("description") or "").strip(),
            created_by=request.user,
        )

        log_audit(
            user=request.user,
            action="CALENDAR_EVENT_CREATED",
            resource_type="CalendarEvent",
            resource_id=oid(event),
            details={"title": event.title, "date": event.event_date.isoformat(), "type": event.event_type},
            request=request,
        )

        serialized = CalendarEventSerializer(event).data
        serialized["category"] = "custom"
        return Response(
            {"success": True, "message": "Calendar event created.", "event": serialized},
            status=status.HTTP_201_CREATED,
        )


class CalendarEventDetailView(APIView):
    """Update or delete a custom calendar event owned by the user (or team event for admin)."""

    permission_classes = [IsAuthenticatedAnyRole]

    def _get_accessible_event(self, request, event_id):
        event = CalendarEvent.objects.filter(pk=event_id).select_related("created_by").first()
        if not event:
            return None, Response(
                {"success": False, "message": "Calendar event not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        can_access = (
            event.created_by_id == request.user.pk
            or request.user.role == "admin"
            or (event.visibility == "team" and request.user.role == "staff")
        )
        if not can_access:
            return None, Response(
                {"success": False, "message": "Forbidden: You cannot modify this calendar event."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return event, None

    def patch(self, request, event_id):
        return self.put(request, event_id)

    def put(self, request, event_id):
        event, err_response = self._get_accessible_event(request, event_id)
        if err_response:
            return err_response

        if "title" in request.data and isinstance(request.data["title"], str) and request.data["title"].strip():
            event.title = request.data["title"].strip()
        if "date" in request.data:
            parsed = parse_date(str(request.data["date"]).strip())
            if parsed is None:
                return Response(
                    {"success": False, "message": "Invalid date format. Expected YYYY-MM-DD."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            event.event_date = parsed
        if "time" in request.data:
            event.event_time = str(request.data["time"] or "").strip()[:20]
        if "description" in request.data:
            event.description = str(request.data["description"] or "").strip()
        if "isCompleted" in request.data:
            event.is_completed = bool(request.data["isCompleted"])
        if "priority" in request.data and request.data["priority"] in {c[0] for c in CalendarEvent.PRIORITY_CHOICES}:
            event.priority = request.data["priority"]
        if "eventType" in request.data and request.data["eventType"] in {c[0] for c in CalendarEvent.TYPE_CHOICES}:
            event.event_type = request.data["eventType"]

        event.save()
        serialized = CalendarEventSerializer(event).data
        serialized["category"] = "custom"
        return Response({"success": True, "event": serialized}, status=status.HTTP_200_OK)

    def delete(self, request, event_id):
        event, err_response = self._get_accessible_event(request, event_id)
        if err_response:
            return err_response

        event.delete()
        return Response({"success": True, "message": "Calendar event deleted."}, status=status.HTTP_200_OK)
