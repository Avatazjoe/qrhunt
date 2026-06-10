from django.contrib import admin
from .models import Asset

@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display  = ("name","asset_type","organization","is_public","usage_count","file_size_bytes")
    list_filter   = ("asset_type","is_public")
    search_fields = ("name","organization__name")
    readonly_fields = ("usage_count","created_at")
