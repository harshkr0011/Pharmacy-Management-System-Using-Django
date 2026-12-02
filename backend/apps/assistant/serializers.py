from rest_framework import serializers
from apps.common.utils import oid
from .models import CalendarEvent


class CalendarEventSerializer(serializers.ModelSerializer):
    """Serializes custom CalendarEvent records with camelCase fields for the React client."""

    id = serializers.SerializerMethodField()
    _id = serializers.SerializerMethodField()
    date = serializers.DateField(source="event_date")
    time = serializers.CharField(source="event_time", required=False, allow_blank=True)
    eventType = serializers.CharField(source="event_type", required=False)
    isCompleted = serializers.BooleanField(source="is_completed", required=False)
    createdBy = serializers.SerializerMethodField()
    source = serializers.SerializerMethodField()

    class Meta:
        model = CalendarEvent
        fields = [
            "id",
            "_id",
            "title",
            "date",
            "time",
            "eventType",
            "priority",
            "visibility",
            "description",
            "isCompleted",
            "createdBy",
            "source",
            "created_at",
        ]

    def get_id(self, obj):
        return oid(obj)

    def get__id(self, obj):
        return oid(obj)

    def get_source(self, _obj):
        return "custom"

    def get_createdBy(self, obj):
        if not obj.created_by_id:
            return None
        return {
            "_id": oid(obj.created_by),
            "name": obj.created_by.name,
            "role": obj.created_by.role,
        }
