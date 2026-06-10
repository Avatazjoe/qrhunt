"""
management/commands/seed_lavapies.py  (v2 — full hierarchy)
Organization → Campaign → Anchors/Businesses/Routes
"""
from django.core.management.base import BaseCommand
from django.contrib.gis.geos import Point
from django.utils import timezone
from datetime import timedelta

BUSINESSES = [
    {"name":"Bar Alegría",     "slug":"bar-alegria",     "lat":40.4080,"lng":-3.7005,"cat":"bar"},
    {"name":"Café del Sol",    "slug":"cafe-del-sol",    "lat":40.4091,"lng":-3.7018,"cat":"cafe"},
    {"name":"La Taberna Roja", "slug":"la-taberna-roja", "lat":40.4075,"lng":-3.6998,"cat":"restaurant"},
    {"name":"El Espacio Libre","slug":"el-espacio-libre","lat":40.4099,"lng":-3.7031,"cat":"cultural"},
    {"name":"La Movida Bar",   "slug":"la-movida-bar",   "lat":40.4066,"lng":-3.7010,"cat":"bar"},
]
ANCHORS = [
    {"title":"Hidden Tapas Reward",    "type":"reward",          "rarity":"rare",     "xp":50, "lat":40.4080,"lng":-3.7005,"biz":0,"caps":[]},
    {"title":"Free Coffee Surprise",   "type":"reward",          "rarity":"uncommon", "xp":30, "lat":40.4091,"lng":-3.7018,"biz":1,"caps":[]},
    {"title":"Mystery Cocktail Drop",  "type":"reward",          "rarity":"epic",     "xp":100,"lat":40.4075,"lng":-3.6998,"biz":2,"caps":["time_limited"]},
    {"title":"Tapas Coupon Station",   "type":"coupon_dispenser","rarity":"common",   "xp":20, "lat":40.4099,"lng":-3.7031,"biz":3,"caps":[]},
    {"title":"Bar Alegría Stamp",      "type":"loyalty_stamp",  "rarity":"common",   "xp":15, "lat":40.4066,"lng":-3.7010,"biz":4,"caps":[]},
    {"title":"El Rastro Secret",       "type":"lore",            "rarity":"uncommon", "xp":25, "lat":40.4060,"lng":-3.7025,"biz":None,"caps":[]},
    {"title":"Graffiti Wall Memory",   "type":"lore",            "rarity":"rare",     "xp":40, "lat":40.4088,"lng":-3.7042,"biz":None,"caps":[]},
    {"title":"The Tabacalera Portal",  "type":"lore",            "rarity":"epic",     "xp":80, "lat":40.4073,"lng":-3.6990,"biz":None,"caps":[]},
    {"title":"Graffiti Route — Start", "type":"route_checkpoint","rarity":"common",   "xp":20, "lat":40.4085,"lng":-3.7008,"biz":None,"caps":[]},
    {"title":"Graffiti Route — Mid",   "type":"route_checkpoint","rarity":"common",   "xp":20, "lat":40.4078,"lng":-3.7022,"biz":None,"caps":[]},
    {"title":"Graffiti Route — End",   "type":"route_checkpoint","rarity":"uncommon", "xp":30, "lat":40.4069,"lng":-3.7035,"biz":None,"caps":[]},
    {"title":"Lavapiés Spirit ✨",      "type":"collectible",     "rarity":"legendary","xp":150,"lat":40.4082,"lng":-3.7015,"biz":None,"caps":["members_only"]},
    {"title":"Urban Fox Token",        "type":"collectible",     "rarity":"rare",     "xp":60, "lat":40.4095,"lng":-3.6995,"biz":None,"caps":[]},
]
STORIES = [
    {"title":"The Tabacalera Underground","faction":"historians","order":1,
     "content":"Before it became Madrid's most celebrated squat-turned-cultural-centre, La Tabacalera was a royal tobacco factory. The revolutionary spirit of its cigarreras never left these walls."},
    {"title":"El Rastro and the Sunday Ritual","faction":"historians","order":2,
     "content":"Every Sunday since 1740, Ribera de Curtidores transforms into Europe's largest open-air market. Old Lavapiés residents say the market has its own ghost — a vendor who never stopped selling."},
    {"title":"The Graffiti Manifesto","faction":"artists","order":1,
     "content":"In the 1980s, Lavapiés became ground zero for Madrid's street art movement. The walls spoke when the newspapers wouldn't."},
    {"title":"Flavours of the World","faction":"foodies","order":1,
     "content":"Walk 200 metres through Lavapiés: a Moroccan spice shop, a Bengali restaurant, a Chinese herb store, a traditional bodega. This compression of the world is not accidental."},
]

class Command(BaseCommand):
    help = "Seed Lavapiés: Organization → Campaign → Businesses/Anchors/Routes."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Wipe and re-seed.")

    def handle(self, *args, **options):
        from django.contrib.auth import get_user_model
        from apps.organizations.models import Organization, OrganizationMember
        from apps.campaigns.models import Campaign, CampaignAnchor
        from apps.businesses.models import Business
        from apps.anchors.models import Anchor
        from apps.stories.models import StoryFragment
        from apps.routes.models import Route, RouteCheckpoint
        User = get_user_model()

        if options["clear"]:
            self.stdout.write("  Clearing seed data…")
            for m in [CampaignAnchor, Anchor, Campaign, Business, StoryFragment, Route]:
                m.objects.all().delete()
            Organization.objects.filter(slug="lavapies-platform").delete()

        # Owner
        owner, _ = User.objects.get_or_create(
            email="seed@qrevents.app",
            defaults={"username":"seed_owner","is_verified":True},
        )
        if _: owner.set_password("seedpassword"); owner.save()

        # Organization
        org, created = Organization.objects.get_or_create(
            slug="lavapies-platform",
            defaults={"owner":owner,"name":"Lavapiés Platform",
                      "plan":Organization.PlanChoices.PRO,
                      "primary_city":"Madrid","primary_country":"ESP",
                      "is_active":True,"is_verified":True,
                      "max_campaigns":10,"max_anchors":200},
        )
        if created:
            OrganizationMember.objects.get_or_create(
                organization=org, user=owner,
                defaults={"role":OrganizationMember.RoleChoices.OWNER}
            )
        self.stdout.write(f"  ✓ Organization: {org.name}")

        # Campaign
        now = timezone.now()
        campaign, _ = Campaign.objects.get_or_create(
            organization=org, title="Lavapiés Hunt — Demo",
            defaults={"description":"The launch demo campaign.",
                      "campaign_type":Campaign.CampaignType.EXPLORATION,
                      "status":Campaign.StatusChoices.ACTIVE,
                      "starts_at":now,"ends_at":now+timedelta(days=365),
                      "city":"Madrid","country":"ESP","max_total_claims":10000},
        )
        self.stdout.write(f"  ✓ Campaign: {campaign.title}")

        # Businesses (linked to org)
        biz_objs = []
        for b in BUSINESSES:
            obj, created = Business.objects.get_or_create(
                slug=b["slug"],
                defaults={"organization":org,"owner":owner,"name":b["name"],
                          "category":b["cat"],"location":Point(b["lng"],b["lat"],srid=4326),
                          "address":f"{b['name']}, Lavapiés, Madrid",
                          "neighborhood":"Lavapiés","city":"Madrid",
                          "subscription_tier":"smart_venue","is_active":True,"is_verified":True},
            )
            biz_objs.append(obj)
            if created: self.stdout.write(f"  ✓ Business: {b['name']}")

        # Stories
        for sf in STORIES:
            obj, created = StoryFragment.objects.get_or_create(
                title=sf["title"],
                defaults={"content":sf["content"],"faction":sf["faction"],
                          "order_in_arc":sf["order"],"neighborhood":"Lavapiés"},
            )
            if created: self.stdout.write(f"  ✓ Story: {sf['title']}")

        # Anchors (linked to campaign + org context)
        anchor_objs = []
        for a in ANCHORS:
            biz_obj = biz_objs[a["biz"]] if a["biz"] is not None else None
            obj, created = Anchor.objects.get_or_create(
                title=a["title"],
                defaults={"campaign":campaign,"anchor_type":a["type"],
                          "location":Point(a["lng"],a["lat"],srid=4326),
                          "radius":20,"rarity":a["rarity"],"xp_reward":a["xp"],
                          "active_from":now,"active_until":now+timedelta(days=365),
                          "max_claims":500,"remaining_claims":500,
                          "business":biz_obj,"is_active":True,
                          "city":"Madrid","country":"ESP",
                          "capabilities":a.get("caps",[]),
                          "asset_url":f"https://assets.qrevents.app/models/{a['type']}.glb"},
            )
            anchor_objs.append(obj)
            if created:
                CampaignAnchor.objects.get_or_create(campaign=campaign, anchor=obj)
                self.stdout.write(f"  ✓ Anchor: {a['title']} ({a['rarity']})")

        # Route
        route, created = Route.objects.get_or_create(
            title="Lavapiés Graffiti Trail",
            defaults={"description":"Follow the street art of Lavapiés.",
                      "route_type":"graffiti","neighborhood":"Lavapiés",
                      "difficulty":"easy","estimated_duration_min":25,
                      "estimated_distance_m":600,"completion_xp":300,
                      "completion_badge_key":"graffiti_master",
                      "completion_badge_name":"Graffiti Master",
                      "completion_badge_emoji":"🎨","is_active":True},
        )
        if created:
            checkpoints = [a for a in anchor_objs if a.anchor_type=="route_checkpoint"]
            for order, cp in enumerate(checkpoints):
                RouteCheckpoint.objects.get_or_create(
                    route=route, anchor=cp,
                    defaults={"order":order,"hint_text":f"Find the marker near {cp.title}"},
                )
            self.stdout.write("  ✓ Route: Lavapiés Graffiti Trail (3 checkpoints)")

        self.stdout.write(self.style.SUCCESS(
            f"\n✅ Seed complete — {org.name} / {campaign.title} / "
            f"{len(biz_objs)} venues / {len(anchor_objs)} anchors"
        ))
