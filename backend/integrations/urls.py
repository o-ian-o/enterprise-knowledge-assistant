from django.urls import path
from .webhook_views import TeamsWebhookView

urlpatterns = [
    path('teams/', TeamsWebhookView.as_view(), name='teams_webhook'),
]
