"""
Serializers for the Chat application.

Handles serialization/deserialization for ChatSession and ChatMessage models,
as well as input validation for chat queries.
"""

from rest_framework import serializers

from chat.models import ChatMessage, ChatSession


class ChatMessageSerializer(serializers.ModelSerializer):
    """
    Serializer for ChatMessage model.

    Exposes all message fields including sources, agent actions,
    and performance metrics for the API response.
    """

    class Meta:
        model = ChatMessage
        fields = [
            "id",
            "session",
            "role",
            "content",
            "sources",
            "agent_actions",
            "confidence_score",
            "retrieval_time_ms",
            "generation_time_ms",
            "token_count",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "session",
            "role",
            "sources",
            "agent_actions",
            "confidence_score",
            "retrieval_time_ms",
            "generation_time_ms",
            "token_count",
            "created_at",
        ]


class ChatSessionSerializer(serializers.ModelSerializer):
    """
    Serializer for ChatSession list and detail views.

    Includes computed message_count and the latest messages for
    detail views.
    """

    message_count = serializers.IntegerField(read_only=True, source="message_count")
    messages = ChatMessageSerializer(many=True, read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = ChatSession
        fields = [
            "id",
            "user",
            "user_email",
            "title",
            "retrieval_mode",
            "document_filter",
            "is_agent_enabled",
            "message_count",
            "messages",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "user_email",
            "title",
            "message_count",
            "messages",
            "created_at",
            "updated_at",
        ]


class ChatSessionListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for session list views.

    Omits full message list for performance; includes only message_count.
    """

    message_count = serializers.SerializerMethodField()

    class Meta:
        model = ChatSession
        fields = [
            "id",
            "title",
            "retrieval_mode",
            "is_agent_enabled",
            "message_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_message_count(self, obj: ChatSession) -> int:
        """Return the message count, preferring annotated value."""
        if hasattr(obj, "_message_count"):
            return obj._message_count
        return obj.message_count


class ChatSessionCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new ChatSession.

    Validates retrieval_mode and document_filter inputs. The user
    is automatically set from the request context.
    """

    class Meta:
        model = ChatSession
        fields = [
            "id",
            "title",
            "retrieval_mode",
            "document_filter",
            "is_agent_enabled",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_retrieval_mode(self, value: str) -> str:
        """Ensure retrieval_mode is one of the allowed choices."""
        allowed = {"rag", "tfidf", "hybrid"}
        if value not in allowed:
            raise serializers.ValidationError(
                f"Invalid retrieval mode '{value}'. Must be one of: {', '.join(sorted(allowed))}"
            )
        return value

    def validate_document_filter(self, value):
        """Ensure document_filter is a list of integers if provided."""
        if value is None:
            return value
        if not isinstance(value, list):
            raise serializers.ValidationError(
                "document_filter must be a list of document IDs."
            )
        for item in value:
            if not isinstance(item, int):
                raise serializers.ValidationError(
                    "Each document ID in document_filter must be an integer."
                )
        return value

    def create(self, validated_data):
        """Create session with the authenticated user."""
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class ChatQuerySerializer(serializers.Serializer):
    """
    Serializer for incoming chat query (POST to send a message).

    Validates the user's message content and optional parameters
    for retrieval mode override and agent activation.
    """

    message = serializers.CharField(
        max_length=10000,
        help_text="The user's message / question.",
    )
    retrieval_mode = serializers.ChoiceField(
        choices=["rag", "tfidf", "hybrid"],
        required=False,
        default=None,
        help_text="Override the session's default retrieval mode for this query.",
    )
    use_agent = serializers.BooleanField(
        required=False,
        default=None,
        help_text="Override the session's agent setting for this query.",
    )
    top_k = serializers.IntegerField(
        required=False,
        default=5,
        min_value=1,
        max_value=20,
        help_text="Number of context chunks to retrieve (1-20).",
    )
