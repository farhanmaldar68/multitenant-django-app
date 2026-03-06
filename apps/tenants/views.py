"""
API views for Tenant management (public schema only).
Only superusers can create / modify tenants.
"""
import logging
from django.core.cache import cache
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Tenant, Domain
from .serializers import TenantSerializer, DomainSerializer

logger = logging.getLogger(__name__)

TENANT_LIST_CACHE_KEY = 'public:tenant_list'
CACHE_TTL = 60 * 15  # 15 min


class IsSuperUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_superuser


class TenantViewSet(viewsets.ModelViewSet):
    """
    CRUD for tenants. Restricted to superusers.
    Redis cache is used for the list endpoint.
    """
    queryset = Tenant.objects.prefetch_related('domains').order_by('name')
    serializer_class = TenantSerializer
    permission_classes = [IsSuperUser]

    def list(self, request, *args, **kwargs):
        cached = cache.get(TENANT_LIST_CACHE_KEY)
        if cached:
            logger.debug('Tenant list served from cache')
            return Response(cached)

        response = super().list(request, *args, **kwargs)
        cache.set(TENANT_LIST_CACHE_KEY, response.data, CACHE_TTL)
        return response

    def perform_create(self, serializer):
        tenant = serializer.save()
        cache.delete(TENANT_LIST_CACHE_KEY)
        logger.info('Tenant created: %s', tenant.schema_name)

    def perform_update(self, serializer):
        serializer.save()
        cache.delete(TENANT_LIST_CACHE_KEY)

    def perform_destroy(self, instance):
        logger.warning('Tenant deleted: %s', instance.schema_name)
        instance.delete()
        cache.delete(TENANT_LIST_CACHE_KEY)

    @action(detail=True, methods=['post'])
    def add_domain(self, request, pk=None):
        tenant = self.get_object()
        serializer = DomainSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(tenant=tenant)
            cache.delete(TENANT_LIST_CACHE_KEY)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
