"""
Search views — query Elasticsearch with tenant-scoped indices.
Results are cached in Redis with a short TTL.
"""
import logging
import hashlib
from django.core.cache import cache
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from elasticsearch import Elasticsearch
from django_tenants.utils import get_current_schema

logger = logging.getLogger(__name__)
SEARCH_CACHE_TTL = 60 * 2  # 2 min


def _es_client() -> Elasticsearch:
    host = settings.ELASTICSEARCH_DSL['default']['hosts']
    return Elasticsearch(f'http://{host}')


def _cache_key(schema: str, query: str, page: int) -> str:
    h = hashlib.md5(f'{schema}:{query}:{page}'.encode()).hexdigest()
    return f'search:{h}'


class UserSearchView(APIView):
    """
    GET /api/search/users/?q=<query>&page=<n>
    Searches the tenant-scoped Elasticsearch index.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        query = request.query_params.get('q', '').strip()
        page = int(request.query_params.get('page', 1))
        page_size = 10
        schema = get_current_schema()

        if not query:
            return Response({'results': [], 'total': 0})

        # Check cache
        key = _cache_key(schema, query, page)
        cached = cache.get(key)
        if cached:
            logger.debug('Search cache hit: %s', key)
            return Response(cached)

        index_name = f'users_{schema}'
        es = _es_client()

        try:
            body = {
                'from': (page - 1) * page_size,
                'size': page_size,
                'query': {
                    'multi_match': {
                        'query': query,
                        'fields': ['username^3', 'email^2', 'first_name', 'last_name', 'profile_bio'],
                        'fuzziness': 'AUTO',
                    }
                },
            }
            resp = es.search(index=index_name, body=body)
            hits = resp['hits']
            results = {
                'total': hits['total']['value'],
                'page': page,
                'results': [h['_source'] for h in hits['hits']],
            }
            cache.set(key, results, SEARCH_CACHE_TTL)
            return Response(results)

        except Exception as exc:
            logger.error('Elasticsearch error: %s', exc)
            return Response({'error': 'Search service unavailable.'}, status=503)


class IndexUserView(APIView):
    """
    POST /api/search/index/  — manually trigger re-indexing (admin only).
    """
    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        from .documents import UserDocument
        try:
            UserDocument().update(UserDocument.django.model.objects.all())
            return Response({'status': 'indexing started'})
        except Exception as exc:
            logger.error('Indexing error: %s', exc)
            return Response({'error': str(exc)}, status=500)
