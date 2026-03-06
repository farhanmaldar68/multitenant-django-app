/**
 * NotificationPanel — displays real-time notifications from the WebSocket.
 */
import React, { useState } from 'react';
import { useNotifications } from '../hooks/useNotifications';

const TYPE_STYLES = {
  info:    { bg: '#e8f4fd', border: '#3b82f6', icon: 'ℹ️' },
  success: { bg: '#ecfdf5', border: '#10b981', icon: '✅' },
  warning: { bg: '#fffbeb', border: '#f59e0b', icon: '⚠️' },
  error:   { bg: '#fef2f2', border: '#ef4444', icon: '❌' },
};

function NotificationItem({ notification, onMarkRead }) {
  const style = TYPE_STYLES[notification.notification_type] || TYPE_STYLES.info;
  return (
    <div
      style={{
        background: style.bg,
        borderLeft: `4px solid ${style.border}`,
        borderRadius: 6,
        padding: '12px 16px',
        marginBottom: 8,
        opacity: notification.is_read ? 0.6 : 1,
        transition: 'opacity 0.2s',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <span style={{ marginRight: 6 }}>{style.icon}</span>
          <strong>{notification.title}</strong>
        </div>
        {!notification.is_read && (
          <button
            onClick={() => onMarkRead(notification.id)}
            style={{
              background: 'none', border: 'none', cursor: 'pointer',
              fontSize: 12, color: '#6b7280',
            }}
          >
            Mark read
          </button>
        )}
      </div>
      <p style={{ margin: '4px 0 0 22px', color: '#374151', fontSize: 14 }}>
        {notification.message}
      </p>
      <small style={{ color: '#9ca3af', marginLeft: 22 }}>
        {new Date(notification.created_at).toLocaleString()}
      </small>
    </div>
  );
}

export default function NotificationPanel() {
  const { notifications, connected, error, markRead, markAllRead, unreadCount } = useNotifications();
  const [open, setOpen] = useState(false);

  return (
    <div style={{ fontFamily: 'system-ui, sans-serif', maxWidth: 480, margin: '20px auto' }}>
      {/* Bell button */}
      <button
        onClick={() => setOpen((o) => !o)}
        style={{
          position: 'relative',
          background: '#1d4ed8',
          color: '#fff',
          border: 'none',
          borderRadius: 8,
          padding: '10px 20px',
          cursor: 'pointer',
          fontSize: 16,
        }}
      >
        🔔 Notifications
        {unreadCount > 0 && (
          <span
            style={{
              position: 'absolute', top: -6, right: -6,
              background: '#ef4444', color: '#fff',
              borderRadius: '50%', width: 20, height: 20,
              fontSize: 11, display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontWeight: 'bold',
            }}
          >
            {unreadCount}
          </span>
        )}
      </button>

      {/* Status bar */}
      <div style={{ fontSize: 12, color: connected ? '#10b981' : '#ef4444', marginTop: 4 }}>
        {connected ? '● Connected' : '○ Reconnecting...'}
        {error && <span style={{ color: '#ef4444', marginLeft: 8 }}>{error}</span>}
      </div>

      {/* Panel */}
      {open && (
        <div
          style={{
            marginTop: 8,
            border: '1px solid #e5e7eb',
            borderRadius: 8,
            padding: 16,
            background: '#fff',
            boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 12 }}>
            <strong style={{ fontSize: 16 }}>Recent Notifications</strong>
            {unreadCount > 0 && (
              <button
                onClick={markAllRead}
                style={{
                  background: 'none', border: 'none', cursor: 'pointer',
                  color: '#3b82f6', fontSize: 13,
                }}
              >
                Mark all read
              </button>
            )}
          </div>

          {notifications.length === 0 ? (
            <p style={{ color: '#9ca3af', textAlign: 'center', padding: '20px 0' }}>
              No notifications yet.
            </p>
          ) : (
            notifications.map((n) => (
              <NotificationItem key={n.id} notification={n} onMarkRead={markRead} />
            ))
          )}
        </div>
      )}
    </div>
  );
}
