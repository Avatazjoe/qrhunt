import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="StoryFragment",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=200)),
                ("content", models.TextField()),
                ("audio_url", models.URLField(blank=True)),
                ("image_url", models.URLField(blank=True)),
                (
                    "faction",
                    models.CharField(
                        choices=[
                            ("none", "None"),
                            ("explorers", "Explorers"),
                            ("foodies", "Foodies"),
                            ("artists", "Artists"),
                            ("historians", "Historians"),
                        ],
                        default="none",
                        max_length=20,
                    ),
                ),
                ("order_in_arc", models.PositiveSmallIntegerField(default=0)),
                ("neighborhood", models.CharField(default="Lavapiés", max_length=100)),
                ("is_published", models.BooleanField(default=True)),
                (
                    "unlocks_next",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="unlocked_by",
                        to="stories.storyfragment",
                    ),
                ),
            ],
            options={
                "db_table": "story_fragments",
                "ordering": ["order_in_arc"],
            },
        ),
    ]
