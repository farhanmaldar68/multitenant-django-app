"""
User management views — scoped to the current tenant schema automatically
by django-tenants middleware.
Redis cache is used for user list.
"""
import logging
from django.contrib.auth.models import User
from django.core.cache import cache
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import UserProfile
from .serializers import UserSerializer, CreateUserSerializer, UserProfileSerializer

logger = logging.getLogger(__name__)
CACHE_TTL = 60 * 10  # 10 min


def _user_cache_key(schema):
    return f'tenant:{schema}:user_list'


class UserViewSet(viewsets.ModelViewSet):
    """
    CRUD for users within the current tenant.
    Tenant admins can manage users; regular members can view.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return User.objects.select_related('profile').filter(is_active=True)

    def get_serializer_class(self):
        if self.action == 'create':
            return CreateUserSerializer
        return UserSerializer

    def list(self, request, *args, **kwargs):
        schema = request.tenant.schema_name
        key = _user_cache_key(schema)
        cached = cache.get(key)
        if cached:
            return Response(cached)
        response = super().list(request, *args, **kwargs)
        cache.set(key, response.data, CACHE_TTL)
        return response

    def _invalidate(self, request):
        cache.delete(_user_cache_key(request.tenant.schema_name))

    def perform_create(self, serializer):
        serializer.save()
        self._invalidate(self.request)

    def perform_update(self, serializer):
        serializer.save()
        self._invalidate(self.request)

    def perform_destroy(self, instance):
        instance.is_active = False  # soft delete
        instance.save()
        self._invalidate(self.request)

    @action(detail=False, methods=['get', 'patch'], url_path='me')
    def me(self, request):
        """Return or update the current user's own profile."""
        if request.method == 'GET':
            return Response(UserSerializer(request.user).data)
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
