"""
Elasticsearch document definition for the search app.
Uses django-elasticsearch-dsl to auto-index User model data.
Each tenant's data is isolated via a per-tenant index name.
"""
import logging
from django.contrib.auth.models import User
from django_elasticsearch_dsl import Document, fields
from django_elasticsearch_dsl.registries import registry
from django_tenants.utils import get_current_schema

logger = logging.getLogger(__name__)


def get_index_name():
    """Return tenant-scoped index name, e.g. 'users_tenant1'."""
    schema = get_current_schema() or 'public'
    return f'users_{schema}'


@registry.register_document
class UserDocument(Document):
    profile_role = fields.KeywordField(attr='profile.role')
    profile_bio = fields.TextField(attr='profile.bio')

    class Index:
        name = 'users_default'  # overridden per-tenant at query time
        settings = {
            'number_of_shards': 1,
            'number_of_replicas': 0,
        }

    class Django:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'is_active']

    def get_index_name(self):
        return get_index_name()
