"""
Notification serializer + API views.
Creating a notification also pushes it over the WebSocket channel.
"""
import logging
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.core.cache import cache
from rest_framework import serializers, viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Notification

logger = logging.getLogger(__name__)
CACHE_TTL = 60 * 5  # 5 min


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'recipient', 'title', 'message', 'notification_type', 'is_read', 'created_at']
        read_only_fields = ['id', 'created_at']


class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)

    def _cache_key(self):
        return f'notif:{self.request.tenant.schema_name}:{self.request.user.id}'

    def list(self, request, *args, **kwargs):
        key = self._cache_key()
        cached = cache.get(key)
        if cached:
            return Response(cached)
        response = super().list(request, *args, **kwargs)
        cache.set(key, response.data, CACHE_TTL)
        return response

    def perform_create(self, serializer):
        notification = serializer.save()
        cache.delete(self._cache_key())
        self._push_ws(notification)

    def _push_ws(self, notification: Notification):
        """Send real-time push to the recipient's WebSocket group."""
        channel_layer = get_channel_layer()
        group = f'notifications_{notification.recipient_id}'
        try:
            async_to_sync(channel_layer.group_send)(
                group,
                {
                    'type': 'notification_message',
                    'id': notification.id,
                    'title': notification.title,
                    'message': notification.message,
                    'notification_type': notification.notification_type,
                    'created_at': notification.created_at.isoformat(),
                }
            )
        except Exception as exc:
            logger.error('WS push failed: %s', exc)

    @action(detail=False, methods=['post'], url_path='mark-all-read')
    def mark_all_read(self, request):
        updated = self.get_queryset().filter(is_read=False).update(is_read=True)
        cache.delete(self._cache_key())
        return Response({'marked_read': updated})

    @action(detail=True, methods=['post'], url_path='mark-read')
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save(update_fields=['is_read'])
        cache.delete(self._cache_key())
        return Response({'status': 'ok'})
