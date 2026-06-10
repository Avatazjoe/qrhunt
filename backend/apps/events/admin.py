from django.contrib import admin
from .models import GameEvent

@admin.register(GameEvent)
class GameEventAdmin(admin.ModelAdmin):
    list_display  = ("event_type","user","campaign","platform","occurred_at")
    list_filter   = ("event_type","platform")
    search_fields = ("user__email","session_id","campaign__title")
    readonly_fields = tuple(f.name for f in GameEvent._meta.fields)

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
