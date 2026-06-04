"""
Chat models for the Enterprise Knowledge Assistant.

Defines ChatSession and ChatMessage models for managing conversational
interactions with the RAG pipeline, including source tracking, agent
action logging, and performance metrics.
"""

import logging

from django.conf import settings
from django.db import models

logger = logging.getLogger(__name__)


class ChatSession(models.Model):
    """
    Represents a conversation session between a user and the assistant.

    Each session tracks the retrieval mode, optional document filters,
    and whether the LangChain agent is enabled for tool-calling capabilities.
    """

    RETRIEVAL_MODE_CHOICES = [
        ("rag", "RAG (Vector Search)"),
        ("tfidf", "TF-IDF Baseline"),
        ("hybrid", "Hybrid (RAG + TF-IDF)"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_sessions",
        help_text="The user who owns this chat session.",
    )
    title = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Auto-generated from the first user message.",
    )
    retrieval_mode = models.CharField(
        max_length=10,
        choices=RETRIEVAL_MODE_CHOICES,
        default="rag",
        help_text="The retrieval strategy used for this session.",
    )
    document_filter = models.JSONField(
        null=True,
        blank=True,
        default=None,
        help_text="Optional list of document IDs to restrict search scope.",
    )
    is_agent_enabled = models.BooleanField(
        default=False,
        help_text="Whether LangChain agent with tool-calling is enabled.",
    )
    is_deleted = models.BooleanField(
        default=False,
        help_text="Soft-delete flag.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["-updated_at"]),
            models.Index(fields=["user", "-updated_at"]),
        ]

    def __str__(self):
        return f"ChatSession({self.id}) - {self.title or 'Untitled'} [{self.retrieval_mode}]"

    @property
    def message_count(self) -> int:
        """Return the total number of messages in this session."""
        return self.messages.count()

    def auto_generate_title(self, first_message: str) -> None:
        """
        Generate a session title from the first user message.
        Truncates to 100 characters and appends ellipsis if needed.
        """
        if not self.title:
            truncated = first_message[:100].strip()
            if len(first_message) > 100:
                truncated += "..."
            self.title = truncated
            self.save(update_fields=["title"])
            logger.debug("Auto-generated title for session %s: %s", self.id, self.title)


class ChatMessage(models.Model):
    """
    Represents a single message in a chat session.

    Stores the message content, role (user/assistant/system), retrieved
    sources with relevance scores, any agent actions taken, and
    performance metrics like retrieval and generation times.
    """

    ROLE_CHOICES = [
        ("user", "User"),
        ("assistant", "Assistant"),
        ("system", "System"),
    ]

    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name="messages",
        help_text="The chat session this message belongs to.",
    )
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        help_text="The role of the message sender.",
    )
    content = models.TextField(
        help_text="The message content.",
    )
    sources = models.JSONField(
        null=True,
        blank=True,
        default=None,
        help_text=(
            "List of source objects: "
            "[{chunk_id, content_preview, relevance_score, document_title, page_number}]"
        ),
    )
    agent_actions = models.JSONField(
        null=True,
        blank=True,
        default=None,
        help_text=(
            "List of agent action objects: "
            "[{tool_name, tool_input, tool_output, status}]"
        ),
    )
    confidence_score = models.FloatField(
        null=True,
        blank=True,
        help_text="Model confidence score (0-1) based on source relevance.",
    )
    retrieval_time_ms = models.IntegerField(
        null=True,
        blank=True,
        help_text="Time spent on context retrieval in milliseconds.",
    )
    generation_time_ms = models.IntegerField(
        null=True,
        blank=True,
        help_text="Time spent on LLM generation in milliseconds.",
    )
    token_count = models.IntegerField(
        null=True,
        blank=True,
        help_text="Approximate token count of the generated response.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["session", "created_at"]),
        ]

    def __str__(self):
        preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"ChatMessage({self.id}) [{self.role}]: {preview}"
