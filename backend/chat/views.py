"""
Views for the Chat application.

Provides REST API endpoints for managing chat sessions and sending messages.
Supports both synchronous JSON responses and Server-Sent Events (SSE) streaming.
"""

import json
import logging
import time
from typing import Generator

from django.db.models import Count
from django.http import StreamingHttpResponse
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from chat.agents import KnowledgeAgent
from chat.models import ChatMessage, ChatSession
from chat.rag_chain import RAGChain
from chat.serializers import (
    ChatMessageSerializer,
    ChatQuerySerializer,
    ChatSessionCreateSerializer,
    ChatSessionListSerializer,
    ChatSessionSerializer,
)

logger = logging.getLogger(__name__)


class ChatSessionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for CRUD operations on ChatSession.

    Endpoints:
        GET    /api/chat/sessions/          — List user's sessions
        POST   /api/chat/sessions/          — Create a new session
        GET    /api/chat/sessions/{id}/      — Retrieve session with messages
        DELETE /api/chat/sessions/{id}/      — Soft-delete a session
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Return non-deleted sessions for the authenticated user."""
        return (
            ChatSession.objects.filter(
                user=self.request.user,
                is_deleted=False,
            )
            .annotate(_message_count=Count("messages"))
            .order_by("-updated_at")
        )

    def get_serializer_class(self):
        """Use lightweight serializer for list, full serializer for detail."""
        if self.action == "list":
            return ChatSessionListSerializer
        if self.action == "create":
            return ChatSessionCreateSerializer
        return ChatSessionSerializer

    def perform_destroy(self, instance):
        """Soft-delete the session instead of hard delete."""
        instance.is_deleted = True
        instance.save(update_fields=["is_deleted"])
        logger.info("Soft-deleted ChatSession %s", instance.id)

    @action(detail=True, methods=["get"])
    def messages(self, request, pk=None):
        """
        Retrieve all messages for a session.

        GET /api/chat/sessions/{id}/messages/
        """
        session = self.get_object()
        messages = session.messages.all().order_by("created_at")
        serializer = ChatMessageSerializer(messages, many=True)
        return Response(serializer.data)


class ChatMessageView(generics.CreateAPIView):
    """
    Send a message to a chat session and receive a response.

    POST /api/chat/sessions/{session_id}/message/

    Accepts a user message, processes it through the RAG chain or
    KnowledgeAgent (depending on session config), and returns the
    assistant's response with sources and metadata.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ChatQuerySerializer

    def get_session(self, session_id: int) -> ChatSession:
        """
        Retrieve and validate the chat session.

        Args:
            session_id: The session's primary key.

        Returns:
            The ChatSession instance.

        Raises:
            Http404 if session not found or doesn't belong to the user.
        """
        try:
            return ChatSession.objects.get(
                id=session_id,
                user=self.request.user,
                is_deleted=False,
            )
        except ChatSession.DoesNotExist:
            from django.http import Http404

            raise Http404("Chat session not found.")

    def _get_chat_history(self, session: ChatSession, limit: int = 10) -> list[dict]:
        """
        Retrieve recent chat history for context.

        Args:
            session: The chat session.
            limit: Maximum number of recent messages to include.

        Returns:
            List of {role, content} dicts.
        """
        recent_messages = (
            session.messages.filter(role__in=["user", "assistant"])
            .order_by("-created_at")[:limit]
        )
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in reversed(recent_messages)
        ]
        return history

    def create(self, request, *args, **kwargs):
        """Handle POST request to send a message."""
        session_id = self.kwargs.get("session_id")
        session = self.get_session(session_id)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_message = serializer.validated_data["message"]
        retrieval_mode = serializer.validated_data.get("retrieval_mode") or session.retrieval_mode
        use_agent = serializer.validated_data.get("use_agent")
        if use_agent is None:
            use_agent = session.is_agent_enabled
        top_k = serializer.validated_data.get("top_k", 5)

        # Auto-generate title from first message
        if session.message_count == 0:
            session.auto_generate_title(user_message)

        # Save user message
        user_msg = ChatMessage.objects.create(
            session=session,
            role="user",
            content=user_message,
        )
        logger.info(
            "User message saved: session=%s, msg_id=%s",
            session.id,
            user_msg.id,
        )

        # Get chat history for context
        chat_history = self._get_chat_history(session)

        # Process through RAG chain or agent
        try:
            if use_agent:
                agent = KnowledgeAgent(
                    retrieval_mode=retrieval_mode,
                    document_filter=session.document_filter,
                )
                result = agent.run(
                    query=user_message,
                    chat_history=chat_history,
                )
                agent_actions = result.get("actions_taken")
            else:
                rag = RAGChain(
                    retrieval_mode=retrieval_mode,
                    document_filter=session.document_filter,
                )
                result = rag.generate(
                    query=user_message,
                    chat_history=chat_history,
                    top_k=top_k,
                )
                agent_actions = None

        except Exception as exc:
            logger.exception("Error processing message for session %s", session.id)
            result = {
                "answer": (
                    "I'm sorry, I encountered an error while processing your "
                    "request. Please try again."
                ),
                "sources": [],
                "confidence": 0.0,
                "retrieval_time_ms": 0,
                "generation_time_ms": 0,
                "token_count": 0,
            }
            agent_actions = [
                {
                    "tool_name": "error",
                    "tool_input": {},
                    "tool_output": str(exc)[:200],
                    "status": "error",
                }
            ]

        # Save assistant message
        assistant_msg = ChatMessage.objects.create(
            session=session,
            role="assistant",
            content=result["answer"],
            sources=result.get("sources"),
            agent_actions=agent_actions,
            confidence_score=result.get("confidence"),
            retrieval_time_ms=result.get("retrieval_time_ms"),
            generation_time_ms=result.get("generation_time_ms"),
            token_count=result.get("token_count"),
        )

        # Touch session updated_at
        session.save(update_fields=["updated_at"])

        logger.info(
            "Assistant response saved: session=%s, msg_id=%s, confidence=%.4f",
            session.id,
            assistant_msg.id,
            result.get("confidence", 0.0),
        )

        response_serializer = ChatMessageSerializer(assistant_msg)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class ChatStreamView(generics.GenericAPIView):
    """
    Server-Sent Events (SSE) streaming endpoint for chat responses.

    GET /api/chat/sessions/{session_id}/stream/?message=<query>

    Streams the assistant's response token-by-token using SSE format.
    Useful for real-time UI updates in the frontend.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        """Handle GET request for SSE streaming."""
        session_id = self.kwargs.get("session_id")
        message = request.query_params.get("message", "")

        if not message:
            return Response(
                {"error": "The 'message' query parameter is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            session = ChatSession.objects.get(
                id=session_id,
                user=request.user,
                is_deleted=False,
            )
        except ChatSession.DoesNotExist:
            return Response(
                {"error": "Chat session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        response = StreamingHttpResponse(
            streaming_content=self._stream_response(session, message),
            content_type="text/event-stream",
        )
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"
        return response

    def _stream_response(
        self, session: ChatSession, message: str
    ) -> Generator[str, None, None]:
        """
        Generator that yields SSE events for a streaming chat response.

        SSE event format:
            data: {"type": "token", "content": "..."}
            data: {"type": "sources", "data": [...]}
            data: {"type": "done", "metadata": {...}}

        Args:
            session: The chat session.
            message: The user's message.

        Yields:
            SSE-formatted strings.
        """
        # Save user message
        ChatMessage.objects.create(
            session=session,
            role="user",
            content=message,
        )

        # Auto-generate title
        if session.message_count <= 1:
            session.auto_generate_title(message)

        # Send start event
        yield self._sse_event({"type": "start", "session_id": session.id})

        # Retrieve context
        retrieval_start = time.perf_counter()
        try:
            rag = RAGChain(
                retrieval_mode=session.retrieval_mode,
                document_filter=session.document_filter,
            )
            context_chunks = rag._retrieve_context(message)
        except Exception as exc:
            logger.exception("Stream retrieval failed")
            yield self._sse_event(
                {"type": "error", "message": f"Retrieval failed: {exc}"}
            )
            return

        retrieval_time_ms = int((time.perf_counter() - retrieval_start) * 1000)

        # Send sources event
        sources = [
            {
                "chunk_id": c.get("chunk_id"),
                "content_preview": c.get("content", "")[:200],
                "relevance_score": c.get("relevance_score", 0.0),
                "document_title": c.get("document_title", "Unknown"),
                "page_number": c.get("page_number"),
            }
            for c in context_chunks
        ]
        yield self._sse_event({"type": "sources", "data": sources})

        # Build prompt and stream LLM response
        user_prompt = rag._build_prompt(message, context_chunks)
        from chat.prompts import RAG_SYSTEM_PROMPT
        from langchain_core.messages import HumanMessage, SystemMessage

        messages = [
            SystemMessage(content=RAG_SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ]

        generation_start = time.perf_counter()
        full_response = ""

        try:
            for chunk in rag.llm.stream(messages):
                token = chunk.content if hasattr(chunk, "content") else str(chunk)
                if token:
                    full_response += token
                    yield self._sse_event({"type": "token", "content": token})
        except Exception as exc:
            logger.exception("Stream generation failed")
            yield self._sse_event(
                {"type": "error", "message": f"Generation failed: {exc}"}
            )
            return

        generation_time_ms = int((time.perf_counter() - generation_start) * 1000)

        # Save assistant message
        confidence = rag._compute_confidence(context_chunks)
        assistant_msg = ChatMessage.objects.create(
            session=session,
            role="assistant",
            content=full_response,
            sources=sources,
            confidence_score=confidence,
            retrieval_time_ms=retrieval_time_ms,
            generation_time_ms=generation_time_ms,
            token_count=max(1, len(full_response) // 4),
        )

        session.save(update_fields=["updated_at"])

        # Send done event with metadata
        yield self._sse_event(
            {
                "type": "done",
                "metadata": {
                    "message_id": assistant_msg.id,
                    "confidence": confidence,
                    "retrieval_time_ms": retrieval_time_ms,
                    "generation_time_ms": generation_time_ms,
                    "token_count": assistant_msg.token_count,
                },
            }
        )

    @staticmethod
    def _sse_event(data: dict) -> str:
        """
        Format a dict as an SSE event string.

        Args:
            data: The event data to serialize.

        Returns:
            SSE-formatted string ending with double newline.
        """
        return f"data: {json.dumps(data)}\n\n"
