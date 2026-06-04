"""
apps/core/models.py
Base abstract models shared across the entire project.
"""
import uuid
from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base model that adds created_at / updated_at to every entity."""
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]


class UUIDModel(models.Model):
    """Abstract base model with UUID primary key."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class BaseModel(UUIDModel, TimeStampedModel):
    """Combined base: UUID pk + timestamps. Use for almost every entity."""

    class Meta:
        abstract = True
        ordering = ["-created_at"]
