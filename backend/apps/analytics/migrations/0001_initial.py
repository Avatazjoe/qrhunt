import uuid

import django.contrib.gis.db.models.fields
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="AnalyticsEvent",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("session_id", models.CharField(blank=True, db_index=True, max_length=64)),
                ("event_type", models.CharField(db_index=True, max_length=50)),
                ("data", models.JSONField(default=dict)),
                ("location", django.contrib.gis.db.models.fields.PointField(blank=True, null=True, spatial_index=True, srid=4326)),
                ("device_id", models.CharField(blank=True, max_length=200)),
                ("app_version", models.CharField(blank=True, max_length=20)),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="analytics_events",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "analytics_events",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="DailyMetrics",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("date", models.DateField(db_index=True, unique=True)),
                ("dau", models.PositiveIntegerField(default=0)),
                ("new_users", models.PositiveIntegerField(default=0)),
                ("anchor_claims", models.PositiveIntegerField(default=0)),
                ("coupon_redemptions", models.PositiveIntegerField(default=0)),
                ("stamp_completions", models.PositiveIntegerField(default=0)),
                ("routes_completed", models.PositiveIntegerField(default=0)),
                ("total_xp_awarded", models.PositiveIntegerField(default=0)),
                ("total_distance_walked_km", models.FloatField(default=0.0)),
            ],
            options={
                "db_table": "daily_metrics",
                "ordering": ["-date"],
            },
        ),
    ]
