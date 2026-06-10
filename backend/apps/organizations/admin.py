from django.contrib import admin
from .models import Organization, OrganizationMember

class MemberInline(admin.TabularInline):
    model = OrganizationMember
    extra = 0

@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name","plan","primary_city","is_active","is_verified","created_at")
    list_filter  = ("plan","is_active","is_verified")
    search_fields = ("name","owner__email")
    inlines = [MemberInline]

@admin.register(OrganizationMember)
class OrgMemberAdmin(admin.ModelAdmin):
    list_display = ("user","organization","role","is_active")
    list_filter  = ("role","is_active")
