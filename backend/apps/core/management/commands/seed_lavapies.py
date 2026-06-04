"""
management/commands/seed_lavapies.py
Seeds the database with realistic Lavapiés anchors, businesses,
story fragments, and a sample route for development/demo purposes.

Usage:
    python manage.py seed_lavapies
    python manage.py seed_lavapies --clear   # wipe and re-seed
"""
from django.core.management.base import BaseCommand
from django.contrib.gis.geos import Point
from django.utils import timezone
from datetime import timedelta


BUSINESSES = [
    {"name": "Bar Alegría",      "slug": "bar-alegria",      "lat": 40.4080, "lng": -3.7005, "cat": "bar"},
    {"name": "Café del Sol",     "slug": "cafe-del-sol",     "lat": 40.4091, "lng": -3.7018, "cat": "cafe"},
    {"name": "La Taberna Roja",  "slug": "la-taberna-roja",  "lat": 40.4075, "lng": -3.6998, "cat": "restaurant"},
    {"name": "El Espacio Libre", "slug": "el-espacio-libre", "lat": 40.4099, "lng": -3.7031, "cat": "cultural"},
    {"name": "La Movida Bar",    "slug": "la-movida-bar",    "lat": 40.4066, "lng": -3.7010, "cat": "bar"},
]

ANCHORS = [
    # Reward anchors near businesses
    {"title": "Hidden Tapas Reward",      "type": "reward",        "rarity": "rare",      "xp": 50,  "lat": 40.4080, "lng": -3.7005, "biz": 0},
    {"title": "Free Coffee Surprise",     "type": "reward",        "rarity": "uncommon",  "xp": 30,  "lat": 40.4091, "lng": -3.7018, "biz": 1},
    {"title": "Mystery Cocktail Drop",    "type": "reward",        "rarity": "epic",      "xp": 100, "lat": 40.4075, "lng": -3.6998, "biz": 2},
    {"title": "Tapas Coupon Station",     "type": "coupon_dispenser","rarity": "common",  "xp": 20,  "lat": 40.4099, "lng": -3.7031, "biz": 3},
    {"title": "Bar Alegría Stamp",        "type": "loyalty_stamp", "rarity": "common",    "xp": 15,  "lat": 40.4066, "lng": -3.7010, "biz": 4},
    # Lore anchors
    {"title": "El Rastro Secret",         "type": "lore",          "rarity": "uncommon",  "xp": 25,  "lat": 40.4060, "lng": -3.7025, "biz": None},
    {"title": "Graffiti Wall Memory",     "type": "lore",          "rarity": "rare",      "xp": 40,  "lat": 40.4088, "lng": -3.7042, "biz": None},
    {"title": "The Tabacalera Portal",    "type": "lore",          "rarity": "epic",      "xp": 80,  "lat": 40.4073, "lng": -3.6990, "biz": None},
    # Route checkpoints
    {"title": "Graffiti Route — Start",   "type": "route_checkpoint","rarity": "common",  "xp": 20,  "lat": 40.4085, "lng": -3.7008, "biz": None},
    {"title": "Graffiti Route — Mid",     "type": "route_checkpoint","rarity": "common",  "xp": 20,  "lat": 40.4078, "lng": -3.7022, "biz": None},
    {"title": "Graffiti Route — End",     "type": "route_checkpoint","rarity": "uncommon","xp": 30,  "lat": 40.4069, "lng": -3.7035, "biz": None},
    # Collectibles
    {"title": "Lavapiés Spirit ✨",        "type": "collectible",   "rarity": "legendary", "xp": 150, "lat": 40.4082, "lng": -3.7015, "biz": None},
    {"title": "Urban Fox Token",          "type": "collectible",   "rarity": "rare",      "xp": 60,  "lat": 40.4095, "lng": -3.6995, "biz": None},
]

STORY_FRAGMENTS = [
    {
        "title": "The Tabacalera Underground",
        "content": (
            "Before it became Madrid's most celebrated squat-turned-cultural-centre, "
            "La Tabacalera was a royal tobacco factory that employed thousands of women "
            "known as 'cigarreras'. Their revolutionary spirit never left these walls."
        ),
        "faction": "historians",
        "order": 1,
    },
    {
        "title": "El Rastro and the Sunday Ritual",
        "content": (
            "Every Sunday morning since 1740, the streets around Ribera de Curtidores "
            "transform into Europe's largest open-air market. Old Lavapiés residents "
            "say the market has its own ghost — a vendor who never stopped selling."
        ),
        "faction": "historians",
        "order": 2,
    },
    {
        "title": "The Graffiti Manifesto",
        "content": (
            "In the 1980s, Lavapiés became ground zero for Madrid's street art movement. "
            "The walls spoke when the newspapers wouldn't. Some of the original murals "
            "are still here if you know where to look."
        ),
        "faction": "artists",
        "order": 1,
    },
    {
        "title": "Flavours of the World in One Block",
        "content": (
            "Walk 200 metres through Lavapiés and you'll pass a Moroccan spice shop, "
            "a Bengali restaurant, a Chinese herb store, and a traditional Spanish bodega. "
            "This compression of the world is not accidental — it's Lavapiés."
        ),
        "faction": "foodies",
        "order": 1,
    },
]


class Command(BaseCommand):
    help = "Seed the database with Lavapiés demo data (anchors, businesses, stories, routes)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Clear existing seed data before re-seeding.",
        )

    def handle(self, *args, **options):
        from django.contrib.auth import get_user_model
        from apps.businesses.models import Business
        from apps.anchors.models import Anchor
        from apps.stories.models import StoryFragment
        from apps.routes.models import Route, RouteCheckpoint

        User = get_user_model()

        if options["clear"]:
            self.stdout.write("  Clearing existing seed data…")
            Anchor.objects.all().delete()
            Business.objects.all().delete()
            StoryFragment.objects.all().delete()
            Route.objects.all().delete()

        # ── Owner user ─────────────────────────────────────────────────
        owner, _ = User.objects.get_or_create(
            email="seed@qrevents.app",
            defaults={"username": "seed_owner", "is_verified": True},
        )
        if _:
            owner.set_password("seedpassword")
            owner.save()
        self.stdout.write("  ✓ Seed owner user ready")

        # ── Businesses ─────────────────────────────────────────────────
        biz_objs = []
        for biz in BUSINESSES:
            obj, created = Business.objects.get_or_create(
                slug=biz["slug"],
                defaults={
                    "owner": owner,
                    "name": biz["name"],
                    "category": biz["cat"],
                    "location": Point(biz["lng"], biz["lat"], srid=4326),
                    "address": f"{biz['name']}, Lavapiés, Madrid",
                    "neighborhood": "Lavapiés",
                    "city": "Madrid",
                    "subscription_tier": "smart_venue",
                    "is_active": True,
                    "is_verified": True,
                },
            )
            biz_objs.append(obj)
            tag = "created" if created else "exists"
            self.stdout.write(f"  ✓ Business {tag}: {biz['name']}")

        # ── Story Fragments ────────────────────────────────────────────
        story_objs = []
        for sf in STORY_FRAGMENTS:
            obj, created = StoryFragment.objects.get_or_create(
                title=sf["title"],
                defaults={
                    "content": sf["content"],
                    "faction": sf["faction"],
                    "order_in_arc": sf["order"],
                    "neighborhood": "Lavapiés",
                    "is_published": True,
                },
            )
            story_objs.append(obj)
            if created:
                self.stdout.write(f"  ✓ Story: {sf['title']}")

        # ── Anchors ────────────────────────────────────────────────────
        now = timezone.now()
        anchor_objs = []
        for a in ANCHORS:
            biz_obj = biz_objs[a["biz"]] if a["biz"] is not None else None
            obj, created = Anchor.objects.get_or_create(
                title=a["title"],
                defaults={
                    "anchor_type": a["type"],
                    "location": Point(a["lng"], a["lat"], srid=4326),
                    "radius": 20,
                    "rarity": a["rarity"],
                    "xp_reward": a["xp"],
                    "active_from": now,
                    "active_until": now + timedelta(days=365),
                    "max_claims": 500,
                    "remaining_claims": 500,
                    "business": biz_obj,
                    "is_active": True,
                    "asset_url": f"https://assets.qrevents.app/models/{a['type']}.glb",
                },
            )
            anchor_objs.append(obj)
            if created:
                self.stdout.write(f"  ✓ Anchor: {a['title']} ({a['rarity']})")

        # ── Sample Route: Lavapiés Graffiti Trail ─────────────────────
        route, created = Route.objects.get_or_create(
            title="Lavapiés Graffiti Trail",
            defaults={
                "description": (
                    "Follow the street art that tells the true story of Lavapiés. "
                    "Three stops, three decades of urban expression."
                ),
                "route_type": "graffiti",
                "neighborhood": "Lavapiés",
                "difficulty": "easy",
                "estimated_duration_min": 25,
                "estimated_distance_m": 600,
                "completion_xp": 300,
                "completion_badge_key": "graffiti_master",
                "completion_badge_name": "Graffiti Master",
                "completion_badge_emoji": "🎨",
                "is_active": True,
            },
        )
        if created:
            # Find the route checkpoint anchors (indices 8, 9, 10 in ANCHORS list)
            checkpoint_anchors = [a for a in anchor_objs if a.anchor_type == "route_checkpoint"]
            for order, cp_anchor in enumerate(checkpoint_anchors):
                RouteCheckpoint.objects.get_or_create(
                    route=route, anchor=cp_anchor,
                    defaults={"order": order, "hint_text": f"Find the marker near {cp_anchor.title}"},
                )
            self.stdout.write("  ✓ Route: Lavapiés Graffiti Trail (3 checkpoints)")

        self.stdout.write(self.style.SUCCESS(
            f"\n✅  Seed complete — {len(biz_objs)} businesses, "
            f"{len(anchor_objs)} anchors, {len(STORY_FRAGMENTS)} stories, 1 route"
        ))
