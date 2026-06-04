"""
URL configuration for the Chat application.

Routes:
    /api/chat/sessions/                          — List / Create sessions
    /api/chat/sessions/{id}/                     — Retrieve / Delete session
    /api/chat/sessions/{id}/messages/            — List messages for session
    /api/chat/sessions/{id}/message/             — Send a new message (POST)
    /api/chat/sessions/{id}/stream/              — SSE streaming endpoint (GET)
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from chat.views import ChatMessageView, ChatSessionViewSet, ChatStreamView

router = DefaultRouter()
router.register(r"sessions", ChatSessionViewSet, basename="chat-session")

urlpatterns = [
    path("", include(router.urls)),
    path(
        "sessions/<int:session_id>/message/",
        ChatMessageView.as_view(),
        name="chat-message",
    ),
    path(
        "sessions/<int:session_id>/stream/",
        ChatStreamView.as_view(),
        name="chat-stream",
    ),
]
