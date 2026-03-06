"""
Tenant model — lives in the PUBLIC schema.
Each Tenant gets its own PostgreSQL schema via django-tenants.
"""
from django.db import models
from django_tenants.models import TenantMixin, DomainMixin


class Tenant(TenantMixin):
    """
    Represents an organisation / tenant.
    auto_create_schema=True tells django-tenants to create a PG schema on save.
    """
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    # Required by django-tenants
    auto_create_schema = True

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Domain(DomainMixin):
    """
    Maps hostnames to tenants.
    e.g.  tenant1.example.com  →  Tenant(schema_name='tenant1')
    """
    class Meta:
        ordering = ['domain']

    def __str__(self):
        return self.domain
