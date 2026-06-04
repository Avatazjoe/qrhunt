from django.contrib import admin
from .models import StoryFragment

@admin.register(StoryFragment)
class StoryFragmentAdmin(admin.ModelAdmin):
    list_display = ("title", "faction", "neighborhood", "order_in_arc", "is_published")
    list_filter = ("faction", "neighborhood", "is_published")
    search_fields = ("title", "content")
