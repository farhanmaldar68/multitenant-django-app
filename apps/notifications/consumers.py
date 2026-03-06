"""
WebSocket consumer for real-time notifications.

Each authenticated user is added to their own group:
    notifications_<user_id>

When a Notification is created, the REST view sends a message to
the user's group, and the consumer broadcasts it over the WebSocket.
"""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer

logger = logging.getLogger(__name__)


class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope.get('user')
        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        self.user = user
        self.group_name = f'notifications_{user.id}'

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        logger.info('WS connected: user=%s group=%s', user.id, self.group_name)

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
            logger.info('WS disconnected: user=%s code=%s', self.user.id, close_code)

    async def receive(self, text_data):
        """
        Handle messages FROM the client (e.g., mark-as-read ping).
        """
        try:
            data = json.loads(text_data)
            action = data.get('action')
            if action == 'ping':
                await self.send(text_data=json.dumps({'type': 'pong'}))
        except json.JSONDecodeError:
            pass

    # ----------------------------------------------------------------
    # Channel layer event handlers (called by group_send)
    # ----------------------------------------------------------------
    async def notification_message(self, event):
        """Forwards a notification event to the WebSocket client."""
        await self.send(text_data=json.dumps({
            'type': 'notification',
            'id': event['id'],
            'title': event['title'],
            'message': event['message'],
            'notification_type': event['notification_type'],
            'created_at': event['created_at'],
        }))
