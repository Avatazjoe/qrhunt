import uuid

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
            name="Quest",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=200)),
                ("description", models.TextField()),
                (
                    "quest_type",
                    models.CharField(
                        choices=[
                            ("daily", "Daily"),
                            ("weekly", "Weekly"),
                            ("event", "Event"),
                            ("permanent", "Permanent"),
                            ("faction", "Faction"),
                        ],
                        default="daily",
                        max_length=15,
                    ),
                ),
                ("conditions", models.JSONField(help_text='e.g. {"type": "anchor_claims", "count": 3, "anchor_type": "reward"}')),
                ("reward_xp", models.PositiveIntegerField(default=50)),
                ("reward_badge_key", models.CharField(blank=True, max_length=64)),
                ("reward_coupon_description", models.CharField(blank=True, max_length=200)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                ("active_from", models.DateTimeField(blank=True, null=True)),
                ("active_until", models.DateTimeField(blank=True, null=True)),
                ("faction_restriction", models.CharField(blank=True, max_length=20)),
            ],
            options={
                "db_table": "quests",
            },
        ),
        migrations.CreateModel(
            name="QuestProgress",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("current_count", models.PositiveIntegerField(default=0)),
                ("is_complete", models.BooleanField(default=False)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                (
                    "quest",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="progress", to="quests.quest"),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="quest_progress",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "quest_progress",
                "unique_together": {("user", "quest")},
            },
        ),
    ]
