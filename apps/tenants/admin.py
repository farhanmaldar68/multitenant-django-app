"""
Admin configuration for multi-tenant management.
Superusers can create/manage tenants and their domains from this panel.
"""
from django.contrib import admin
from django_tenants.admin import TenantAdminMixin
from .models import Tenant, Domain


class DomainInline(admin.TabularInline):
    model = Domain
    extra = 1


@admin.register(Tenant)
class TenantAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'schema_name', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'schema_name')
    inlines = [DomainInline]
    readonly_fields = ('created_at',)


@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ('domain', 'tenant', 'is_primary')
    list_filter = ('is_primary',)
    search_fields = ('domain',)
