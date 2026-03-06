from django.urls import path
from .views import UserSearchView, IndexUserView

urlpatterns = [
    path('users/', UserSearchView.as_view(), name='search-users'),
    path('index/', IndexUserView.as_view(), name='search-index'),
]
