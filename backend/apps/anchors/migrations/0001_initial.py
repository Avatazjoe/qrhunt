import uuid

import django.contrib.gis.db.models.fields
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("businesses", "0001_initial"),
        ("stories", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Anchor",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    "anchor_type",
                    models.CharField(
                        choices=[
                            ("reward", "Reward"),
                            ("lore", "Lore Fragment"),
                            ("route_checkpoint", "Route Checkpoint"),
                            ("faction_node", "Faction Node"),
                            ("event_trigger", "Event Trigger"),
                            ("collectible", "Collectible"),
                            ("loyalty_stamp", "Loyalty Stamp Station"),
                            ("coupon_dispenser", "Coupon Dispenser"),
                            ("membership_gate", "Membership Gate"),
                            ("referral_point", "Referral Activation Point"),
                        ],
                        max_length=30,
                    ),
                ),
                ("subtype", models.CharField(blank=True, max_length=50)),
                ("title", models.CharField(max_length=200)),
                ("description", models.TextField(blank=True)),
                ("location", django.contrib.gis.db.models.fields.PointField(srid=4326)),
                ("radius", models.PositiveSmallIntegerField(default=20, help_text="Activation geofence radius in metres (10–30).")),
                ("neighborhood", models.CharField(default="Lavapiés", max_length=100)),
                (
                    "rarity",
                    models.CharField(
                        choices=[
                            ("common", "Common"),
                            ("uncommon", "Uncommon"),
                            ("rare", "Rare"),
                            ("epic", "Epic"),
                            ("legendary", "Legendary"),
                        ],
                        default="common",
                        max_length=15,
                    ),
                ),
                ("xp_reward", models.PositiveIntegerField(default=10)),
                ("active_from", models.DateTimeField(default=django.utils.timezone.now)),
                ("active_until", models.DateTimeField(blank=True, null=True)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                ("max_claims", models.PositiveIntegerField(blank=True, help_text="Max total claims. Null = unlimited.", null=True)),
                (
                    "remaining_claims",
                    models.PositiveIntegerField(blank=True, help_text="Auto-decremented on each claim.", null=True),
                ),
                ("total_claims", models.PositiveIntegerField(default=0)),
                ("asset_url", models.URLField(blank=True, help_text="URL to the .glb / .gltf 3D model asset.")),
                ("asset_scale", models.FloatField(default=1.0)),
                ("thumbnail_url", models.URLField(blank=True)),
                ("geohash", models.CharField(blank=True, db_index=True, max_length=12)),
                (
                    "business",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="anchors",
                        to="businesses.business",
                    ),
                ),
                (
                    "story_fragment",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="anchors",
                        to="stories.storyfragment",
                    ),
                ),
            ],
            options={
                "db_table": "anchors",
            },
        ),
        migrations.CreateModel(
            name="AnchorClaim",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    "status",
                    models.CharField(
                        choices=[("pending", "Pending"), ("confirmed", "Confirmed"), ("rejected", "Rejected")],
                        default="pending",
                        max_length=15,
                    ),
                ),
                ("claim_lat", models.FloatField()),
                ("claim_lng", models.FloatField()),
                ("distance_at_claim_m", models.FloatField(help_text="Distance from anchor at claim time (metres).")),
                ("xp_awarded", models.PositiveIntegerField(default=0)),
                ("device_id", models.CharField(blank=True, max_length=200)),
                (
                    "anchor",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="claims", to="anchors.anchor"),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="anchor_claims",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "anchor_claims",
                "unique_together": {("anchor", "user")},
            },
        ),
    ]
