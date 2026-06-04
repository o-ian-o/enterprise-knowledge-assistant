"""
LangChain custom tools for the Enterprise Knowledge Assistant agent.

Provides realistic but simulated enterprise tools (email drafting, ticket
creation, meeting scheduling) alongside real tools that query the knowledge
base (document search, document summarization).
"""

import logging
import uuid
from datetime import datetime
from typing import Optional

from django.conf import settings
from langchain_core.tools import tool
from langchain_ollama import ChatOllama

from embeddings.services import EmbeddingService
from embeddings.vector_store import VectorStoreService

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helper: Get LLM instance
# ---------------------------------------------------------------------------

def _get_llm() -> ChatOllama:
    """Return a configured ChatOllama instance."""
    return ChatOllama(
        model=getattr(settings, "OLLAMA_MODEL", "llama3"),
        base_url=getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434"),
        temperature=0.1,
        num_predict=1024,
    )


# ---------------------------------------------------------------------------
# Simulated Tools
# ---------------------------------------------------------------------------

@tool
def draft_email(recipient: str, subject: str, body_context: str) -> str:
    """Draft a professional email based on the provided context.

    Use this tool when the user asks you to compose, write, or draft an email.
    The tool generates a formatted email draft that the user can review and send.

    Args:
        recipient: Email address or name of the recipient.
        subject: Subject line for the email.
        body_context: Key points or context to include in the email body.

    Returns:
        A formatted email draft ready for review.
    """
    logger.info("DraftEmailTool invoked: recipient=%s, subject=%s", recipient, subject)

    draft_id = f"DRAFT-{uuid.uuid4().hex[:8].upper()}"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    email_draft = f"""
╔══════════════════════════════════════════════════╗
║                  EMAIL DRAFT                      ║
║  Draft ID: {draft_id}                  ║
╚══════════════════════════════════════════════════╝

To:      {recipient}
Subject: {subject}
Date:    {timestamp}

---

Dear {recipient.split('@')[0] if '@' in recipient else recipient},

{body_context}

Best regards,
Enterprise Knowledge Assistant

---
[Draft saved with ID: {draft_id}]
[Status: PENDING REVIEW — User must approve before sending]
""".strip()

    logger.info("Email draft created: %s", draft_id)
    return email_draft


@tool
def create_ticket(
    title: str,
    description: str,
    priority: str = "medium",
    category: str = "general",
) -> str:
    """Create a support or IT ticket for tracking issues and requests.

    Use this tool when the user wants to report a problem, request support,
    or log an issue. The tool creates a simulated ticket with a tracking ID.

    Args:
        title: Brief title summarizing the issue or request.
        description: Detailed description of the issue or request.
        priority: Priority level — 'low', 'medium', 'high', or 'critical'.
        category: Category — 'general', 'it_support', 'hr', 'facilities',
                  'security', or 'other'.

    Returns:
        Ticket confirmation with tracking ID and details.
    """
    valid_priorities = ("low", "medium", "high", "critical")
    if priority.lower() not in valid_priorities:
        priority = "medium"

    valid_categories = ("general", "it_support", "hr", "facilities", "security", "other")
    if category.lower() not in valid_categories:
        category = "general"

    ticket_id = f"TKT-{uuid.uuid4().hex[:8].upper()}"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    logger.info("CreateTicketTool invoked: title=%s, priority=%s", title, priority)

    ticket_confirmation = f"""
╔══════════════════════════════════════════════════╗
║              TICKET CREATED                       ║
╚══════════════════════════════════════════════════╝

Ticket ID:    {ticket_id}
Status:       OPEN
Created:      {timestamp}

Title:        {title}
Priority:     {priority.upper()}
Category:     {category.replace('_', ' ').title()}

Description:
{description}

---
[Ticket {ticket_id} has been created and assigned to the appropriate team]
[You will receive updates at your registered email address]
""".strip()

    logger.info("Ticket created: %s (priority=%s)", ticket_id, priority)
    return ticket_confirmation


@tool
def schedule_meeting(
    title: str,
    attendees: str,
    proposed_time: str,
    duration: str = "30 minutes",
    agenda: str = "",
) -> str:
    """Draft a calendar invite / meeting request.

    Use this tool when the user wants to set up, schedule, or arrange a meeting.
    The tool generates a formatted meeting invite for review.

    Args:
        title: Title of the meeting.
        attendees: Comma-separated list of attendee names or emails.
        proposed_time: Proposed date and time for the meeting.
        duration: Duration of the meeting (e.g., '30 minutes', '1 hour').
        agenda: Optional meeting agenda or discussion topics.

    Returns:
        Formatted meeting invite ready for review.
    """
    meeting_id = f"MTG-{uuid.uuid4().hex[:8].upper()}"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    attendee_list = [a.strip() for a in attendees.split(",") if a.strip()]
    formatted_attendees = "\n".join(f"  • {a}" for a in attendee_list)

    logger.info("ScheduleMeetingTool invoked: title=%s, attendees=%d", title, len(attendee_list))

    meeting_invite = f"""
╔══════════════════════════════════════════════════╗
║              MEETING INVITE                       ║
║  Meeting ID: {meeting_id}                ║
╚══════════════════════════════════════════════════╝

Title:          {title}
Proposed Time:  {proposed_time}
Duration:       {duration}
Created:        {timestamp}

Attendees:
{formatted_attendees}

Agenda:
{agenda if agenda else '(No agenda provided — to be discussed)'}

---
[Meeting invite {meeting_id} drafted]
[Status: PENDING — Awaiting user confirmation to send invites]
""".strip()

    logger.info("Meeting invite drafted: %s", meeting_id)
    return meeting_invite


# ---------------------------------------------------------------------------
# Real Tools (backed by actual services)
# ---------------------------------------------------------------------------

@tool
def search_documents(query: str) -> str:
    """Search the enterprise knowledge base for relevant document excerpts.

    Use this tool when you need additional context to answer a question,
    or when the user explicitly asks to search for information.

    Args:
        query: The search query to find relevant documents.

    Returns:
        Formatted list of relevant document excerpts with source metadata.
    """
    logger.info("SearchDocumentsTool invoked: query=%s", query[:80])

    try:
        embedding_service = EmbeddingService()
        vector_store = VectorStoreService()

        query_embedding = embedding_service.generate_embedding(query)
        results = vector_store.search(query_embedding=query_embedding, n_results=5)

        if not results:
            return "No relevant documents found for the query."

        # Handle both list-of-dicts and ChromaDB dict-of-lists formats
        formatted_results: list[str] = []

        if isinstance(results, list):
            for i, result in enumerate(results, start=1):
                title = result.get("document_title", "Unknown")
                page = result.get("page_number", "N/A")
                content = result.get("content", "")[:300]
                score = result.get("relevance_score", 0.0)
                formatted_results.append(
                    f"[Result {i}] {title} (Page {page}) — Score: {score:.4f}\n{content}\n"
                )
        elif isinstance(results, dict):
            documents = results.get("documents", [[]])[0] if results.get("documents") else []
            metadatas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
            distances = results.get("distances", [[]])[0] if results.get("distances") else []

            for i, doc in enumerate(documents):
                meta = metadatas[i] if i < len(metadatas) else {}
                dist = distances[i] if i < len(distances) else 1.0
                score = max(0.0, 1.0 - dist)
                title = meta.get("document_title", "Unknown")
                page = meta.get("page_number", "N/A")
                formatted_results.append(
                    f"[Result {i + 1}] {title} (Page {page}) — Score: {score:.4f}\n{doc[:300]}\n"
                )

        output = f"Found {len(formatted_results)} relevant document(s):\n\n" + "\n---\n".join(
            formatted_results
        )
        logger.info("SearchDocumentsTool returned %d results", len(formatted_results))
        return output

    except Exception as exc:
        logger.exception("SearchDocumentsTool failed")
        return f"Error searching documents: {exc}"


@tool
def summarize_document(document_id: str) -> str:
    """Summarize a specific document from the knowledge base.

    Use this tool when the user asks for a summary or overview of a
    particular document. Retrieves all chunks for the document and
    generates a concise summary using the LLM.

    Args:
        document_id: The ID of the document to summarize.

    Returns:
        A concise summary of the document's content.
    """
    logger.info("SummarizeDocumentTool invoked: document_id=%s", document_id)

    try:
        from documents.models import DocumentChunk

        chunks = DocumentChunk.objects.filter(
            document_id=document_id
        ).order_by("chunk_index")

        if not chunks.exists():
            return f"No content found for document ID: {document_id}"

        document_title = "Unknown"
        if hasattr(chunks.first(), "document") and chunks.first().document:
            document_title = getattr(chunks.first().document, "title", "Unknown")

        # Combine chunk content (limit to avoid exceeding context window)
        combined_content = "\n\n".join(
            chunk.content for chunk in chunks[:20]  # Cap at 20 chunks
        )

        # Truncate if too long
        max_chars = 8000
        if len(combined_content) > max_chars:
            combined_content = combined_content[:max_chars] + "\n\n[Content truncated...]"

        llm = _get_llm()
        from langchain_core.messages import HumanMessage, SystemMessage

        messages = [
            SystemMessage(
                content=(
                    "You are a document summarization assistant. Provide a clear, "
                    "concise summary of the following document content. Highlight "
                    "key points, main topics, and important details. Structure "
                    "your summary with bullet points for readability."
                )
            ),
            HumanMessage(
                content=(
                    f"Please summarize the following document: '{document_title}'\n\n"
                    f"--- DOCUMENT CONTENT ---\n{combined_content}\n--- END ---"
                )
            ),
        ]

        response = llm.invoke(messages)
        summary = response.content if hasattr(response, "content") else str(response)

        output = (
            f"📄 Summary of: {document_title} (ID: {document_id})\n"
            f"{'=' * 50}\n\n{summary}\n\n"
            f"[Based on {chunks.count()} document chunks]"
        )

        logger.info("SummarizeDocumentTool completed for document %s", document_id)
        return output

    except Exception as exc:
        logger.exception("SummarizeDocumentTool failed for document %s", document_id)
        return f"Error summarizing document: {exc}"


# ---------------------------------------------------------------------------
# Tool registry
# ---------------------------------------------------------------------------

def get_all_tools() -> list:
    """
    Return a list of all available LangChain tools for the agent.

    Returns:
        List of tool callables decorated with @tool.
    """
    return [
        draft_email,
        create_ticket,
        schedule_meeting,
        search_documents,
        summarize_document,
    ]
