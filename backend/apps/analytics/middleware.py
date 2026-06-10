"""apps/analytics/middleware.py — lightweight request tracking"""
import logging
logger = logging.getLogger(__name__)

class RequestAnalyticsMiddleware:
    """Fire-and-forget page-view tracker (excludes admin + static)."""
    EXCLUDE_PATHS = ("/admin/", "/static/", "/media/", "/__debug__/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not any(request.path.startswith(p) for p in self.EXCLUDE_PATHS):
            if request.user.is_authenticated and request.method in ("POST",):
                from .tasks import track_event
                track_event.delay(
                    user_id=str(request.user.id),
                    event_type="api_request",
                    data={"path": request.path, "method": request.method, "status": response.status_code},
                )
        return response
