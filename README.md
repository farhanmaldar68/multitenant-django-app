# Multi-Tenant Django Application

A production-ready multi-tenant web application built with Django, featuring isolated per-tenant PostgreSQL schemas, Redis caching, Elasticsearch-powered search, and real-time WebSocket notifications via a React frontend.

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                        Client Requests                           │
│              (HTTP via DRF REST API / WS via Channels)           │
└────────────────────────────┬─────────────────────────────────────┘
                             │
                ┌────────────▼─────────────┐
                │  TenantMainMiddleware     │  ← resolves schema from Host header
                └────────────┬─────────────┘
                             │
          ┌──────────────────┼──────────────────┐
          │                  │                  │
   ┌──────▼──────┐   ┌───────▼──────┐  ┌───────▼──────┐
   │ Public URLs │   │ Tenant URLs  │  │  WS Consumer │
   │ (tenants)   │   │(users/notif/ │  │(notifications│
   │             │   │  search)     │  │  /consumer)  │
   └──────┬──────┘   └───────┬──────┘  └───────┬──────┘
          │                  │                  │
   ┌──────▼──────────────────▼──────────────────▼──────┐
   │                   PostgreSQL                       │
   │  ┌────────────┐  ┌──────────────┐  ┌───────────┐  │
   │  │public schema│  │tenant1 schema│  │tenant2 .. │  │
   │  │  (Tenant,  │  │ (User,       │  │           │  │
   │  │   Domain)  │  │  Profile,    │  │           │  │
   │  └────────────┘  │  Notification│  └───────────┘  │
   │                  └──────────────┘                  │
   └────────────────────────────────────────────────────┘
          │                  │                  │
   ┌──────▼──────┐   ┌───────▼──────┐  ┌───────▼──────┐
   │    Redis    │   │Elasticsearch │  │ React Frontend│
   │  (cache +  │   │ (per-tenant  │  │  (WebSocket   │
   │ ch. layers)│   │   indices)   │  │  client)      │
   └─────────────┘   └──────────────┘  └───────────────┘
```

### Key Design Decisions

**Multi-tenancy via `django-tenants`**: Each tenant gets an isolated PostgreSQL schema. The `TenantMainMiddleware` inspects the `Host` header on every request and sets the active schema automatically — no application code changes needed.

**Public vs Private schemas**: The `public` schema holds shared models (`Tenant`, `Domain`). Every tenant schema holds user-specific models (`UserProfile`, `Notification`). This prevents data leakage between tenants at the database level.

**Redis for two purposes**: As a Django cache backend (with tenant-namespaced keys) and as the backing store for Django Channels' channel layer (WebSocket message routing).

**Elasticsearch with tenant-scoped indices**: Each tenant's data is indexed under `users_<schema_name>`, ensuring search isolation.

**Daphne / ASGI**: The application runs under Daphne (ASGI server) so that both HTTP and WebSocket connections are handled by a single process.

---

## Project Structure

```
multitenant_app/
├── config/
│   ├── settings.py          # All Django settings
│   ├── urls.py              # Tenant (private) URL conf
│   ├── urls_public.py       # Public schema URL conf
│   ├── asgi.py              # ASGI + Channels routing
│   └── wsgi.py
├── apps/
│   ├── tenants/             # PUBLIC SCHEMA — Tenant & Domain models
│   │   ├── models.py
│   │   ├── admin.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── users/               # PRIVATE SCHEMA — UserProfile
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── admin.py
│   ├── notifications/       # PRIVATE SCHEMA — Notification + WebSocket
│   │   ├── models.py
│   │   ├── consumers.py     # Django Channels consumer
│   │   ├── routing.py       # WS URL patterns
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── admin.py
│   └── search/              # PRIVATE SCHEMA — Elasticsearch
│       ├── documents.py     # ES document mapping
│       ├── views.py
│       └── urls.py
├── frontend/                # React app
│   ├── src/
│   │   ├── hooks/useNotifications.js   # WS hook
│   │   ├── components/NotificationPanel.js
│   │   ├── App.js
│   │   └── index.js
│   └── package.json
├── tests/
│   └── test_app.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── manage.py
└── .env.example
```

---

## Setup Instructions

### Prerequisites

- Docker & Docker Compose (recommended), **or** Python 3.11+, PostgreSQL 15, Redis 7, Elasticsearch 8

### Quick Start with Docker

```bash
# 1. Clone and configure
git clone <your-repo-url>
cd multitenant_app
cp .env.example .env          # edit values if needed

# 2. Start all services
docker-compose up --build

# 3. Create a superuser (in a new terminal)
docker-compose exec web python manage.py createsuperuser

# 4. Create your first tenant via Django Admin
#    Visit http://localhost:8000/admin/
#    → Tenants → Add Tenant
#    Schema name: acme  |  Name: Acme Corp
#    Domain: acme.localhost  (mark as primary)

# 5. Start the React frontend
cd frontend && npm install && npm start
# Visit http://localhost:3000
```

### Manual Setup (without Docker)

```bash
# 1. Create virtual environment
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Set DB_*, REDIS_URL, ELASTICSEARCH_HOST

# 3. Create PostgreSQL database
createdb multitenant_db

# 4. Run migrations
python manage.py migrate_schemas --shared   # public schema
python manage.py migrate_schemas            # tenant schemas

# 5. Create superuser
python manage.py createsuperuser

# 6. Collect static files
python manage.py collectstatic --noinput

# 7. Start the server (ASGI — supports WebSockets)
daphne -b 0.0.0.0 -p 8000 config.asgi:application
```

---

## API Reference

### Public Schema Endpoints (`public` schema / no tenant header)

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/tenants/` | List all tenants (superuser only) |
| POST | `/api/tenants/` | Create tenant |
| GET | `/api/tenants/{id}/` | Retrieve tenant |
| PATCH | `/api/tenants/{id}/` | Update tenant |
| DELETE | `/api/tenants/{id}/` | Delete tenant |
| POST | `/api/tenants/{id}/add_domain/` | Add domain to tenant |

### Tenant Endpoints (send `Host: <tenant-domain>`)

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/users/` | List users (cached) |
| POST | `/api/users/` | Create user |
| GET | `/api/users/me/` | Current user profile |
| PATCH | `/api/users/me/` | Update own profile |
| GET | `/api/notifications/` | List notifications (cached) |
| POST | `/api/notifications/` | Create + push notification |
| POST | `/api/notifications/{id}/mark-read/` | Mark one read |
| POST | `/api/notifications/mark-all-read/` | Mark all read |
| GET | `/api/search/users/?q=<query>` | Full-text search |
| POST | `/api/search/index/` | Re-index tenant data (admin) |

### WebSocket

```
ws://<tenant-domain>:8000/ws/notifications/
```

Messages received from server:
```json
{
  "type": "notification",
  "id": 42,
  "title": "New message",
  "message": "You have a new message.",
  "notification_type": "info",
  "created_at": "2024-01-15T10:30:00Z"
}
```

Client can send:
```json
{ "action": "ping" }
```

---

## Redis Caching Strategy

| Cache Key Pattern | TTL | Invalidated On |
|---|---|---|
| `public:tenant_list` | 15 min | tenant create/update/delete |
| `tenant:<schema>:user_list` | 10 min | user create/update/delete |
| `notif:<schema>:<user_id>` | 5 min | notification create/mark-read |
| `search:<md5_hash>` | 2 min | automatic expiry |

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Security Notes

- Tenant isolation is enforced at the PostgreSQL schema level — a bug in application code cannot leak data across tenants.
- WebSocket connections require authentication; unauthenticated connections are closed with code `4001`.
- All CRUD endpoints require authentication; tenant management requires superuser.
- CORS is restricted to `localhost:3000` by default — update `CORS_ALLOWED_ORIGINS` in settings for production.
- Use `DEBUG=False` and a strong `SECRET_KEY` in production.
