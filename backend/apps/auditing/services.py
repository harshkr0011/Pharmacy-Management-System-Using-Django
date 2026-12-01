import logging
from django.db import transaction

logger = logging.getLogger(__name__)


def log_audit(
    *,
    user=None,
    action,
    resource_type,
    resource_id=None,
    details=None,
    request=None,
):
    try:
        from .models import AuditLog

        ip = ""
        if request is not None:
            forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
            if forwarded and isinstance(forwarded, str):
                ip = forwarded.split(",")[0].strip()
            else:
                ip = request.META.get("REMOTE_ADDR") or ""
            ip = str(ip)[:100]

        u_id = user.pk if user and hasattr(user, "pk") else None
        u_name = getattr(user, "name", None) or "System / Anonymous"
        u_role = getattr(user, "role", None) or "anonymous"

        with transaction.atomic():
            return AuditLog.objects.create(
                user_id=u_id,
                user_name=u_name,
                user_role=u_role,
                action=action,
                resource_type=resource_type,
                resource_id=str(resource_id) if resource_id is not None else "",
                details=details or {},
                ip_address=ip,
            )
    except Exception as exc:
        logger.warning(f"[AuditLog Error]: {exc}")
        return None
