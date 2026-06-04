import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("anchors", "0001_initial"),
        ("businesses", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CashbackWallet",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("pending_balance", models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ("total_earned", models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ("total_redeemed", models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                (
                    "business",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="cashback_wallets", to="businesses.business"),
                ),
                (
                    "user",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="cashback_wallets", to=settings.AUTH_USER_MODEL),
                ),
            ],
            options={
                "db_table": "cashback_wallets",
                "unique_together": {("user", "business")},
            },
        ),
        migrations.CreateModel(
            name="Coupon",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("code", models.CharField(blank=True, max_length=32, unique=True)),
                ("title", models.CharField(max_length=200)),
                ("description", models.TextField(blank=True)),
                (
                    "discount_type",
                    models.CharField(
                        choices=[
                            ("free_item", "Free Item"),
                            ("percentage", "Percentage Discount"),
                            ("fixed", "Fixed Amount Off"),
                            ("bogo", "2-for-1"),
                        ],
                        default="free_item",
                        max_length=15,
                    ),
                ),
                ("discount_value", models.DecimalField(decimal_places=2, default=0, max_digits=8)),
                ("expires_at", models.DateTimeField()),
                ("is_redeemed", models.BooleanField(db_index=True, default=False)),
                ("redeemed_at", models.DateTimeField(blank=True, null=True)),
                (
                    "anchor",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="coupons",
                        to="anchors.anchor",
                    ),
                ),
                (
                    "business",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="coupons", to="businesses.business"),
                ),
                (
                    "user",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="coupons", to=settings.AUTH_USER_MODEL),
                ),
            ],
            options={
                "db_table": "coupons",
            },
        ),
        migrations.CreateModel(
            name="Membership",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("tier_name", models.CharField(max_length=100)),
                ("price_monthly", models.DecimalField(decimal_places=2, max_digits=8)),
                ("benefits", models.JSONField(default=dict)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                ("started_at", models.DateTimeField(auto_now_add=True)),
                ("expires_at", models.DateTimeField()),
                ("auto_renew", models.BooleanField(default=True)),
                (
                    "business",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="memberships", to="businesses.business"),
                ),
                (
                    "user",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="memberships", to=settings.AUTH_USER_MODEL),
                ),
            ],
            options={
                "db_table": "memberships",
            },
        ),
        migrations.CreateModel(
            name="StampCard",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("stamps_required", models.PositiveSmallIntegerField(default=5)),
                ("current_stamps", models.PositiveSmallIntegerField(default=0)),
                ("completion_reward_description", models.CharField(blank=True, max_length=200)),
                ("times_completed", models.PositiveIntegerField(default=0)),
                ("is_active", models.BooleanField(default=True)),
                ("double_stamp_days", models.JSONField(default=list, help_text='Days with double stamps. e.g. ["tue", "wed"]')),
                ("double_stamp_start_hour", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("double_stamp_end_hour", models.PositiveSmallIntegerField(blank=True, null=True)),
                (
                    "business",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="stamp_cards", to="businesses.business"),
                ),
                (
                    "user",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="stamp_cards", to=settings.AUTH_USER_MODEL),
                ),
            ],
            options={
                "db_table": "stamp_cards",
                "unique_together": {("user", "business")},
            },
        ),
        migrations.CreateModel(
            name="CashbackTransaction",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=8)),
                (
                    "transaction_type",
                    models.CharField(choices=[("credit", "Credit"), ("debit", "Debit (Redemption)")], max_length=15),
                ),
                ("description", models.CharField(max_length=200)),
                ("reference", models.CharField(blank=True, max_length=100)),
                (
                    "wallet",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="transactions", to="loyalty.cashbackwallet"),
                ),
            ],
            options={
                "db_table": "cashback_transactions",
            },
        ),
        migrations.CreateModel(
            name="StampEvent",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("stamps_added", models.PositiveSmallIntegerField(default=1)),
                ("was_double", models.BooleanField(default=False)),
                (
                    "source",
                    models.CharField(choices=[("anchor", "Anchor"), ("manual", "Manual"), ("purchase", "Purchase")], default="anchor", max_length=30),
                ),
                ("completed_card", models.BooleanField(default=False)),
                (
                    "anchor",
                    models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to="anchors.anchor"),
                ),
                (
                    "stamp_card",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="events", to="loyalty.stampcard"),
                ),
            ],
            options={
                "db_table": "stamp_events",
            },
        ),
    ]
