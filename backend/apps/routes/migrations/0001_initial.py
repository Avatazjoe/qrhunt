import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("anchors", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Route",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=200)),
                ("description", models.TextField(blank=True)),
                ("neighborhood", models.CharField(default="Lavapiés", max_length=100)),
                ("thumbnail_url", models.URLField(blank=True)),
                (
                    "route_type",
                    models.CharField(
                        choices=[
                            ("graffiti", "Graffiti"),
                            ("sculpture", "Sculpture"),
                            ("historical", "Historical"),
                            ("cultural", "Cultural"),
                            ("food", "Food Trail"),
                            ("nightlife", "Nightlife"),
                        ],
                        default="cultural",
                        max_length=30,
                    ),
                ),
                ("estimated_duration_min", models.PositiveSmallIntegerField(default=30)),
                ("estimated_distance_m", models.PositiveIntegerField(default=1000)),
                (
                    "difficulty",
                    models.CharField(choices=[("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")], default="easy", max_length=10),
                ),
                ("is_active", models.BooleanField(default=True)),
                ("completion_xp", models.PositiveIntegerField(default=500)),
                ("completion_badge_key", models.CharField(blank=True, max_length=64)),
                ("completion_badge_name", models.CharField(blank=True, max_length=128)),
                ("completion_badge_emoji", models.CharField(default="🏆", max_length=8)),
                ("completion_gift_card_description", models.CharField(blank=True, max_length=200)),
            ],
            options={
                "db_table": "routes",
            },
        ),
        migrations.CreateModel(
            name="RouteCheckpoint",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("order", models.PositiveSmallIntegerField(default=0)),
                ("hint_text", models.CharField(blank=True, max_length=300)),
                (
                    "anchor",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="route_checkpoints", to="anchors.anchor"),
                ),
                (
                    "route",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="checkpoints", to="routes.route"),
                ),
            ],
            options={
                "db_table": "route_checkpoints",
                "ordering": ["order"],
                "unique_together": {("route", "anchor")},
            },
        ),
        migrations.CreateModel(
            name="RouteProgress",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("is_complete", models.BooleanField(default=False)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("checkpoints_completed", models.ManyToManyField(blank=True, to="routes.routecheckpoint")),
                (
                    "route",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="progress", to="routes.route"),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="route_progress",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "route_progress",
                "unique_together": {("user", "route")},
            },
        ),
    ]
