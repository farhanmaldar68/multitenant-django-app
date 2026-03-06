/**
 * useNotifications — custom hook that:
 *  1. Opens a WebSocket connection to the Django Channels server
 *  2. Maintains a list of notifications in local state
 *  3. Exposes helpers to mark notifications as read
 */
import { useState, useEffect, useCallback, useRef } from 'react';

const WS_URL = process.env.REACT_APP_WS_URL || 'ws://localhost:8000/ws/notifications/';

export function useNotifications() {
  const [notifications, setNotifications] = useState([]);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState(null);
  const wsRef = useRef(null);
  const reconnectTimer = useRef(null);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      setError(null);
      // Ping every 30s to keep connection alive
      ws.pingInterval = setInterval(() => ws.send(JSON.stringify({ action: 'ping' })), 30000);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'notification') {
          setNotifications((prev) => [data, ...prev]);
        }
      } catch (e) {
        console.warn('WS message parse error', e);
      }
    };

    ws.onclose = () => {
      setConnected(false);
      clearInterval(ws.pingInterval);
      // Reconnect after 3s
      reconnectTimer.current = setTimeout(connect, 3000);
    };

    ws.onerror = () => {
      setError('WebSocket connection error');
      ws.close();
    };
  }, []);

  useEffect(() => {
    connect();
    return () => {
      clearTimeout(reconnectTimer.current);
      wsRef.current?.close();
    };
  }, [connect]);

  const markRead = useCallback((id) => {
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, is_read: true } : n))
    );
    // Optionally call the REST API to persist
    fetch(`/api/notifications/${id}/mark-read/`, { method: 'POST', credentials: 'include' });
  }, []);

  const markAllRead = useCallback(() => {
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    fetch('/api/notifications/mark-all-read/', { method: 'POST', credentials: 'include' });
  }, []);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return { notifications, connected, error, markRead, markAllRead, unreadCount };
}
