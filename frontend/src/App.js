import React from 'react';
import NotificationPanel from './components/NotificationPanel';

function App() {
  return (
    <div style={{ padding: 24 }}>
      <h1 style={{ fontFamily: 'system-ui, sans-serif', marginBottom: 16 }}>
        Multi-Tenant App — Real-time Notifications
      </h1>
      <NotificationPanel />
    </div>
  );
}

export default App;
