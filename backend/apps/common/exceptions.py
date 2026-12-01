import logging
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from django.http import Http404

logger = logging.getLogger(__name__)


class DomainError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def custom_exception_handler(exc, context):
    # Handle custom domain exceptions first
    if isinstance(exc, DomainError):
        return Response(
            {"success": False, "message": exc.message},
            status=exc.status_code,
        )

    # Call REST framework's default exception handler first to get standard response
    response = exception_handler(exc, context)

    if response is not None:
        message = ""
        if isinstance(response.data, dict):
            if "detail" in response.data:
                message = str(response.data["detail"])
            elif "message" in response.data:
                message = str(response.data["message"])
            elif "non_field_errors" in response.data:
                message = " ".join([str(e) for e in response.data["non_field_errors"]])
            else:
                # Field errors: concatenate
                errors = []
                for field, errs in response.data.items():
                    if isinstance(errs, list):
                        errors.append(f"{field}: {' '.join([str(e) for e in errs])}")
                    else:
                        errors.append(f"{field}: {errs}")
                message = "; ".join(errors)
        elif isinstance(response.data, list):
            message = " ".join([str(e) for e in response.data])
        else:
            message = str(response.data)

        # Standardize message for auth and permission errors
        if response.status_code == 401:
            if not message or "given token not valid" in message.lower() or "token is invalid" in message.lower() or "expired" in message.lower():
                message = "Invalid or expired token."
            elif "credentials were not provided" in message.lower():
                message = "Authentication required. No token provided."

        response.data = {
            "success": False,
            "message": message,
        }
        return response

    if isinstance(exc, Http404):
        return Response(
            {"success": False, "message": "Resource not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    if isinstance(exc, DjangoValidationError):
        msg = "; ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
        return Response(
            {"success": False, "message": msg or "Validation error."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Unhandled server exception
    logger.exception("Unhandled server error: %s", exc)
    msg = str(exc)
    code = 500
    if isinstance(exc, ValueError) and "expected a number" in msg.lower():
        code = 400
    elif any(k in msg.lower() for k in ["insufficient", "cannot become negative", "mandatory", "required"]):
        code = 400
    return Response(
        {"success": False, "message": msg or "Internal server error."},
        status=code,
    )
