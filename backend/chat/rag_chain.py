"""
RAG retrieval chain for the Enterprise Knowledge Assistant.

Implements the core RAG pipeline with support for three retrieval modes:
- rag: Pure vector-based semantic search via ChromaDB
- tfidf: TF-IDF keyword-based baseline retrieval
- hybrid: Merges results from both and re-ranks by reciprocal rank fusion

Tracks retrieval and generation timing, computes confidence scores,
and integrates with Ollama (Llama 3) via langchain-ollama.
"""

import logging
import time
from typing import Any, Optional

from django.conf import settings
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

from chat.prompts import (
    CHUNK_TEMPLATE,
    CONTEXT_TEMPLATE,
    RAG_SYSTEM_PROMPT,
)
from embeddings.services import EmbeddingService
from embeddings.tfidf_baseline import TFIDFRetriever
from embeddings.vector_store import VectorStoreService

logger = logging.getLogger(__name__)


class RAGChain:
    """
    Retrieval-Augmented Generation chain.

    Retrieves relevant context from the knowledge base, builds a prompt
    with the retrieved chunks, and generates an answer using the Ollama LLM.

    Attributes:
        retrieval_mode: One of 'rag', 'tfidf', or 'hybrid'.
        document_filter: Optional list of document IDs to restrict search.
        llm: The ChatOllama LLM instance.
        embedding_service: Service to generate query embeddings.
        vector_store: ChromaDB vector store service.
        tfidf_retriever: TF-IDF baseline retriever.
    """

    def __init__(
        self,
        retrieval_mode: str = "rag",
        document_filter: Optional[list[int]] = None,
    ) -> None:
        """
        Initialize the RAG chain.

        Args:
            retrieval_mode: Retrieval strategy — 'rag', 'tfidf', or 'hybrid'.
            document_filter: Optional list of document IDs to scope retrieval.
        """
        if retrieval_mode not in ("rag", "tfidf", "hybrid"):
            raise ValueError(
                f"Invalid retrieval_mode '{retrieval_mode}'. "
                "Must be one of: 'rag', 'tfidf', 'hybrid'."
            )

        self.retrieval_mode = retrieval_mode
        self.document_filter = document_filter

        ollama_base_url = getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")
        ollama_model = getattr(settings, "OLLAMA_MODEL", "llama3")

        self.llm = ChatOllama(
            model=ollama_model,
            base_url=ollama_base_url,
            temperature=0.1,
            num_predict=1024,
        )

        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()
        self.tfidf_retriever = TFIDFRetriever()

        logger.info(
            "RAGChain initialized: mode=%s, model=%s, base_url=%s",
            self.retrieval_mode,
            ollama_model,
            ollama_base_url,
        )

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def _retrieve_rag(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """
        Retrieve context chunks via vector similarity search.

        Args:
            query: The user's question.
            top_k: Number of results to retrieve.

        Returns:
            List of chunk dicts with keys: chunk_id, content, document_title,
            page_number, relevance_score.
        """
        try:
            query_embedding = self.embedding_service.generate_embedding(query)
            raw_results = self.vector_store.search(
                query_embedding=query_embedding,
                n_results=top_k,
                document_filter=self.document_filter,
            )
            return self._normalize_results(raw_results, source="rag")
        except Exception:
            logger.exception("RAG retrieval failed for query: %s", query[:100])
            return []

    def _retrieve_tfidf(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """
        Retrieve context chunks via TF-IDF keyword search.

        Args:
            query: The user's question.
            top_k: Number of results to retrieve.

        Returns:
            List of chunk dicts with the same schema as _retrieve_rag.
        """
        try:
            raw_results = self.tfidf_retriever.search(
                query=query,
                n_results=top_k,
                document_filter=self.document_filter,
            )
            return self._normalize_results(raw_results, source="tfidf")
        except Exception:
            logger.exception("TF-IDF retrieval failed for query: %s", query[:100])
            return []

    def _retrieve_context(
        self, query: str, top_k: int = 5
    ) -> list[dict[str, Any]]:
        """
        Retrieve context chunks using the configured retrieval mode.

        For hybrid mode, results from both RAG and TF-IDF are merged
        using Reciprocal Rank Fusion (RRF) and de-duplicated.

        Args:
            query: The user's question.
            top_k: Number of results to return.

        Returns:
            Sorted list of context chunk dicts.
        """
        if self.retrieval_mode == "rag":
            return self._retrieve_rag(query, top_k)

        if self.retrieval_mode == "tfidf":
            return self._retrieve_tfidf(query, top_k)

        # Hybrid mode: merge & re-rank
        rag_results = self._retrieve_rag(query, top_k)
        tfidf_results = self._retrieve_tfidf(query, top_k)
        return self._reciprocal_rank_fusion(rag_results, tfidf_results, top_k)

    # ------------------------------------------------------------------
    # Hybrid merge utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _reciprocal_rank_fusion(
        list_a: list[dict[str, Any]],
        list_b: list[dict[str, Any]],
        top_k: int,
        k: int = 60,
    ) -> list[dict[str, Any]]:
        """
        Merge two ranked lists using Reciprocal Rank Fusion (RRF).

        RRF score for document d across lists:
            score(d) = Σ 1 / (k + rank_i(d))

        where k is a constant (default 60) that mitigates the impact of
        high rankings from a single list.

        Args:
            list_a: First ranked list of chunk dicts.
            list_b: Second ranked list of chunk dicts.
            top_k: Number of results to return.
            k: RRF constant.

        Returns:
            Merged and re-ranked list of chunk dicts.
        """
        scores: dict[str, float] = {}
        chunk_map: dict[str, dict[str, Any]] = {}

        for rank, chunk in enumerate(list_a):
            chunk_id = str(chunk.get("chunk_id", rank))
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank + 1)
            chunk_map[chunk_id] = chunk

        for rank, chunk in enumerate(list_b):
            chunk_id = str(chunk.get("chunk_id", f"b_{rank}"))
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank + 1)
            if chunk_id not in chunk_map:
                chunk_map[chunk_id] = chunk

        sorted_ids = sorted(scores, key=lambda cid: scores[cid], reverse=True)

        merged: list[dict[str, Any]] = []
        for chunk_id in sorted_ids[:top_k]:
            chunk = chunk_map[chunk_id].copy()
            chunk["relevance_score"] = round(scores[chunk_id], 6)
            chunk["retrieval_method"] = "hybrid"
            merged.append(chunk)

        return merged

    @staticmethod
    def _normalize_results(
        raw_results: Any, source: str
    ) -> list[dict[str, Any]]:
        """
        Normalize raw retrieval results into a consistent schema.

        Handles both list-of-dict and ChromaDB-style dict-of-lists formats.

        Args:
            raw_results: Raw output from the retrieval backend.
            source: Label for the retrieval method ('rag' or 'tfidf').

        Returns:
            Normalized list of chunk dicts.
        """
        normalized: list[dict[str, Any]] = []

        if isinstance(raw_results, list):
            for item in raw_results:
                normalized.append(
                    {
                        "chunk_id": item.get("chunk_id") or item.get("id"),
                        "content": item.get("content", ""),
                        "document_title": item.get("document_title", "Unknown"),
                        "page_number": item.get("page_number"),
                        "relevance_score": float(item.get("relevance_score", 0.0)),
                        "retrieval_method": source,
                    }
                )
        elif isinstance(raw_results, dict):
            # ChromaDB returns {ids: [[]], documents: [[]], metadatas: [[]], distances: [[]]}
            ids = raw_results.get("ids", [[]])[0] if raw_results.get("ids") else []
            documents = raw_results.get("documents", [[]])[0] if raw_results.get("documents") else []
            metadatas = raw_results.get("metadatas", [[]])[0] if raw_results.get("metadatas") else []
            distances = raw_results.get("distances", [[]])[0] if raw_results.get("distances") else []

            for i, doc_id in enumerate(ids):
                meta = metadatas[i] if i < len(metadatas) else {}
                # ChromaDB distances are L2; convert to a similarity score
                distance = distances[i] if i < len(distances) else 1.0
                similarity = max(0.0, 1.0 - distance)

                normalized.append(
                    {
                        "chunk_id": doc_id,
                        "content": documents[i] if i < len(documents) else "",
                        "document_title": meta.get("document_title", "Unknown"),
                        "page_number": meta.get("page_number"),
                        "relevance_score": round(similarity, 6),
                        "retrieval_method": source,
                    }
                )

        return normalized

    # ------------------------------------------------------------------
    # Prompt construction
    # ------------------------------------------------------------------

    def _build_prompt(
        self, query: str, context_chunks: list[dict[str, Any]]
    ) -> str:
        """
        Build the user prompt by formatting retrieved chunks into the
        context template.

        Args:
            query: The user's original question.
            context_chunks: List of normalized chunk dicts.

        Returns:
            Formatted prompt string ready for the LLM.
        """
        if not context_chunks:
            formatted_chunks = "(No relevant context was found in the knowledge base.)"
        else:
            chunk_texts: list[str] = []
            for i, chunk in enumerate(context_chunks, start=1):
                chunk_texts.append(
                    CHUNK_TEMPLATE.format(
                        index=i,
                        document_title=chunk.get("document_title", "Unknown"),
                        page_number=chunk.get("page_number", "N/A"),
                        relevance_score=chunk.get("relevance_score", 0.0),
                        content=chunk.get("content", ""),
                    )
                )
            formatted_chunks = "\n".join(chunk_texts)

        return CONTEXT_TEMPLATE.format(
            context_chunks=formatted_chunks,
            query=query,
        )

    # ------------------------------------------------------------------
    # Chat history conversion
    # ------------------------------------------------------------------

    @staticmethod
    def _build_chat_history(
        chat_history: Optional[list[dict[str, str]]] = None,
    ) -> list:
        """
        Convert a list of {role, content} dicts to LangChain message objects.

        Args:
            chat_history: Optional conversation history.

        Returns:
            List of LangChain BaseMessage instances.
        """
        messages: list = []
        if not chat_history:
            return messages

        for msg in chat_history:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))
            elif role == "system":
                messages.append(SystemMessage(content=content))

        return messages

    # ------------------------------------------------------------------
    # Confidence scoring
    # ------------------------------------------------------------------

    @staticmethod
    def _compute_confidence(context_chunks: list[dict[str, Any]]) -> float:
        """
        Compute a confidence score based on the relevance scores of
        retrieved context chunks.

        Uses a weighted average where higher-ranked chunks contribute
        more to the overall confidence.

        Args:
            context_chunks: Retrieved and scored context chunks.

        Returns:
            Confidence score between 0.0 and 1.0.
        """
        if not context_chunks:
            return 0.0

        weights = [1.0 / (i + 1) for i in range(len(context_chunks))]
        total_weight = sum(weights)

        weighted_sum = sum(
            w * chunk.get("relevance_score", 0.0)
            for w, chunk in zip(weights, context_chunks)
        )

        confidence = weighted_sum / total_weight if total_weight > 0 else 0.0
        return round(min(max(confidence, 0.0), 1.0), 4)

    # ------------------------------------------------------------------
    # Token estimation
    # ------------------------------------------------------------------

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """
        Rough token count estimation (≈ 1 token per 4 characters for English).

        Args:
            text: The text to estimate tokens for.

        Returns:
            Estimated token count.
        """
        return max(1, len(text) // 4)

    # ------------------------------------------------------------------
    # Main generation
    # ------------------------------------------------------------------

    def generate(
        self,
        query: str,
        chat_history: Optional[list[dict[str, str]]] = None,
        top_k: int = 5,
    ) -> dict[str, Any]:
        """
        Run the full RAG pipeline: retrieve context, build prompt, generate.

        Args:
            query: The user's question.
            chat_history: Optional list of previous messages as
                [{role: str, content: str}, ...].
            top_k: Number of context chunks to retrieve.

        Returns:
            Dict containing:
                - answer (str): The generated response.
                - sources (list[dict]): Retrieved source chunks with metadata.
                - confidence (float): Confidence score 0-1.
                - retrieval_time_ms (int): Retrieval duration in ms.
                - generation_time_ms (int): LLM generation duration in ms.
                - retrieval_mode (str): The mode used.
                - token_count (int): Estimated token count.
        """
        logger.info(
            "Generating response: mode=%s, query=%s",
            self.retrieval_mode,
            query[:80],
        )

        # --- Retrieval phase ---
        retrieval_start = time.perf_counter()
        try:
            context_chunks = self._retrieve_context(query, top_k)
        except Exception:
            logger.exception("Context retrieval failed")
            context_chunks = []
        retrieval_time_ms = int((time.perf_counter() - retrieval_start) * 1000)

        # --- Prompt construction ---
        user_prompt = self._build_prompt(query, context_chunks)
        history_messages = self._build_chat_history(chat_history)

        messages = [
            SystemMessage(content=RAG_SYSTEM_PROMPT),
            *history_messages,
            HumanMessage(content=user_prompt),
        ]

        # --- Generation phase ---
        generation_start = time.perf_counter()
        try:
            response = self.llm.invoke(messages)
            answer = response.content if hasattr(response, "content") else str(response)
        except Exception:
            logger.exception("LLM generation failed")
            answer = (
                "I'm sorry, I encountered an error while generating a response. "
                "Please try again later or contact support."
            )
        generation_time_ms = int((time.perf_counter() - generation_start) * 1000)

        # --- Post-processing ---
        confidence = self._compute_confidence(context_chunks)
        token_count = self._estimate_tokens(answer)

        sources = [
            {
                "chunk_id": chunk.get("chunk_id"),
                "content_preview": (chunk.get("content", "")[:200] + "...")
                if len(chunk.get("content", "")) > 200
                else chunk.get("content", ""),
                "relevance_score": chunk.get("relevance_score", 0.0),
                "document_title": chunk.get("document_title", "Unknown"),
                "page_number": chunk.get("page_number"),
            }
            for chunk in context_chunks
        ]

        result = {
            "answer": answer,
            "sources": sources,
            "confidence": confidence,
            "retrieval_time_ms": retrieval_time_ms,
            "generation_time_ms": generation_time_ms,
            "retrieval_mode": self.retrieval_mode,
            "token_count": token_count,
        }

        logger.info(
            "Response generated: confidence=%.4f, retrieval=%dms, generation=%dms, tokens≈%d",
            confidence,
            retrieval_time_ms,
            generation_time_ms,
            token_count,
        )

        return result
