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
            name="Business",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=200)),
                ("slug", models.SlugField(max_length=200, unique=True)),
                ("description", models.TextField(blank=True)),
                (
                    "category",
                    models.CharField(
                        choices=[
                            ("bar", "Bar"),
                            ("restaurant", "Restaurant"),
                            ("cafe", "Café"),
                            ("cultural", "Cultural Venue"),
                            ("music", "Music Venue"),
                            ("shop", "Shop"),
                            ("coworking", "Coworking"),
                            ("other", "Other"),
                        ],
                        default="bar",
                        max_length=20,
                    ),
                ),
                ("location", django.contrib.gis.db.models.fields.PointField(srid=4326)),
                ("address", models.CharField(max_length=300)),
                ("neighborhood", models.CharField(default="Lavapiés", max_length=100)),
                ("city", models.CharField(default="Madrid", max_length=100)),
                ("postal_code", models.CharField(blank=True, max_length=10)),
                ("phone", models.CharField(blank=True, max_length=20)),
                ("email", models.EmailField(blank=True, max_length=254)),
                ("website", models.URLField(blank=True)),
                ("instagram_handle", models.CharField(blank=True, max_length=100)),
                ("logo", models.ImageField(blank=True, null=True, upload_to="business_logos/")),
                ("cover_image", models.ImageField(blank=True, null=True, upload_to="business_covers/")),
                (
                    "subscription_tier",
                    models.CharField(
                        choices=[
                            ("basic", "Basic (€39/mo)"),
                            ("smart_venue", "Smart Venue (€69/mo)"),
                            ("cultural_partner", "Cultural Partner (€99–149/mo)"),
                        ],
                        default="basic",
                        max_length=20,
                    ),
                ),
                ("is_active", models.BooleanField(default=True)),
                ("is_verified", models.BooleanField(default=False)),
                ("subscription_expires_at", models.DateTimeField(blank=True, null=True)),
                ("opening_hours", models.JSONField(blank=True, default=dict)),
                ("total_anchor_claims", models.PositiveIntegerField(default=0)),
                ("total_coupon_redemptions", models.PositiveIntegerField(default=0)),
                ("total_stamp_completions", models.PositiveIntegerField(default=0)),
                (
                    "owner",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="owned_businesses",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "businesses",
                "verbose_name_plural": "businesses",
            },
        ),
    ]
