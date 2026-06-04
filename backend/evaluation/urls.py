from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import EvaluationRunViewSet

router = DefaultRouter()
router.register(r'', EvaluationRunViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
