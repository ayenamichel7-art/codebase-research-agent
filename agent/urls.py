from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RepositoryViewSet, ResearchSessionViewSet

router = DefaultRouter()
router.register(r'repositories', RepositoryViewSet)
router.register(r'sessions', ResearchSessionViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
