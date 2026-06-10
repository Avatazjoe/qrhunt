"""apps/core/exceptions.py"""
import logging
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Normalise all errors to:
    { "error": { "code": "...", "message": "...", "details": {...} } }
    """
    response = exception_handler(exc, context)

    if response is not None:
        error_data = {
            "error": {
                "code": getattr(exc, "default_code", "error"),
                "message": str(exc.detail) if hasattr(exc, "detail") else str(exc),
                "details": response.data,
                "status": response.status_code,
            }
        }
        response.data = error_data
        return response

    # Handle Django validation errors not caught by DRF
    if isinstance(exc, DjangoValidationError):
        return Response(
            {"error": {"code": "validation_error", "message": str(exc), "status": 400}},
            status=status.HTTP_400_BAD_REQUEST,
        )

    logger.exception("Unhandled exception", exc_info=exc)
    return None


class GeofenceValidationError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "You must be within range to perform this action."
    default_code = "geofence_validation_error"


class RewardExhaustedError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "This reward is no longer available."
    default_code = "reward_exhausted"


class AlreadyClaimedError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "You have already claimed this reward."
    default_code = "already_claimed"


class AnchorNotActiveError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "This anchor is not currently active."
    default_code = "anchor_not_active"
