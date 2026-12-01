from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from apps.common.exceptions import DomainError


def oid(instance):
    if instance is None:
        return None
    return str(getattr(instance, "pk", instance))


def parse_int_id(value):
    """Return a positive integer primary key from int/str/dict, or None if invalid."""
    if isinstance(value, dict):
        value = value.get("id") or value.get("_id")
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.isdigit():
            parsed = int(stripped)
            return parsed if parsed > 0 else None
    return None


def parse_pagination(query_params, default_limit=50, max_limit=100):
    """Parse page and limit query params, raising DomainError(400) on invalid integers."""
    try:
        page = max(1, int(query_params.get("page", 1)))
        limit = max(1, min(max_limit, int(query_params.get("limit", default_limit))))
    except (TypeError, ValueError):
        raise DomainError("Invalid pagination parameters 'page' or 'limit'.", 400)
    return page, limit


def parse_aware_datetime(value, *, end_of_day=False, field_name="date"):
    """Parse a date or ISO datetime string into a timezone-aware datetime, raising DomainError(400) if invalid."""
    if not isinstance(value, str) or not value.strip():
        raise DomainError(f"Invalid {field_name} format.", 400)

    raw = value.strip()
    dt = parse_datetime(raw)
    if dt is None:
        d = parse_date(raw)
        if d is None:
            raise DomainError(f"Invalid {field_name} format '{raw}'. Expected YYYY-MM-DD or ISO-8601.", 400)
        from datetime import datetime, time

        t = time(23, 59, 59, 999999) if end_of_day else time(0, 0, 0, 0)
        dt = datetime.combine(d, t)

    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt
