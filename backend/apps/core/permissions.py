"""apps/core/permissions.py"""
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsOwnerOrReadOnly(BasePermission):
    """Object-level: allow safe methods to anyone; writes only to owner."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return obj == request.user or getattr(obj, "user", None) == request.user


class IsBusinessOwner(BasePermission):
    """Allow access only to the business owner."""

    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user


class IsVerifiedUser(BasePermission):
    """Allow access only to users with a verified email."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "is_verified", False)
        )
