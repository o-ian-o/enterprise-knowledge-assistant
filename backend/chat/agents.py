"""
LangChain agent for the Enterprise Knowledge Assistant.

Wraps the RAG chain with tool-calling capabilities using a ReAct-style
agent. Falls back gracefully to RAG-only mode when the agent encounters
errors.
"""

import logging
import time
from typing import Any, Optional

from django.conf import settings
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_ollama import ChatOllama

from chat.prompts import AGENT_SYSTEM_PROMPT
from chat.rag_chain import RAGChain
from chat.tools import get_all_tools

logger = logging.getLogger(__name__)


class KnowledgeAgent:
    """
    LangChain ReAct agent with enterprise tools and RAG fallback.

    The agent can answer questions using the knowledge base and additionally
    perform actions such as drafting emails, creating tickets, scheduling
    meetings, and searching/summarizing documents.

    If the agent encounters errors during tool execution, it falls back
    to a standard RAG-only response.

    Attributes:
        llm: ChatOllama LLM instance.
        tools: List of LangChain tools available to the agent.
        agent_executor: The configured AgentExecutor.
        rag_chain: Fallback RAGChain instance.
    """

    def __init__(
        self,
        tools: Optional[list] = None,
        retrieval_mode: str = "rag",
        document_filter: Optional[list[int]] = None,
    ) -> None:
        """
        Initialize the KnowledgeAgent.

        Args:
            tools: Optional list of LangChain tools. Defaults to all
                available tools from chat.tools.
            retrieval_mode: Retrieval mode for the fallback RAG chain.
            document_filter: Optional document ID filter.
        """
        ollama_base_url = getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")
        ollama_model = getattr(settings, "OLLAMA_MODEL", "llama3")

        self.llm = ChatOllama(
            model=ollama_model,
            base_url=ollama_base_url,
            temperature=0.1,
            num_predict=2048,
        )

        self.tools = tools if tools is not None else get_all_tools()
        self.rag_chain = RAGChain(
            retrieval_mode=retrieval_mode,
            document_filter=document_filter,
        )

        self.agent_executor = self._build_agent()

        logger.info(
            "KnowledgeAgent initialized with %d tools, model=%s",
            len(self.tools),
            ollama_model,
        )

    def _build_agent(self) -> AgentExecutor:
        """
        Build the LangChain ReAct agent with the configured tools and prompt.

        Returns:
            Configured AgentExecutor instance.
        """
        # Build the ReAct-style prompt
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", AGENT_SYSTEM_PROMPT),
                MessagesPlaceholder(variable_name="chat_history", optional=True),
                ("human", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ]
        )

        agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt,
        )

        executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            max_iterations=5,
            max_execution_time=120,
            handle_parsing_errors=True,
            return_intermediate_steps=True,
            early_stopping_method="generate",
        )

        return executor

    @staticmethod
    def _format_chat_history(
        chat_history: Optional[list[dict[str, str]]] = None,
    ) -> list:
        """
        Convert raw chat history dicts to LangChain message objects.

        Args:
            chat_history: Optional list of {role, content} dicts.

        Returns:
            List of LangChain message objects.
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

    @staticmethod
    def _extract_actions(
        intermediate_steps: list,
    ) -> list[dict[str, Any]]:
        """
        Extract a serializable list of agent actions from LangChain's
        intermediate steps.

        Args:
            intermediate_steps: List of (AgentAction, observation) tuples.

        Returns:
            List of action dicts with keys: tool_name, tool_input,
            tool_output, status.
        """
        actions: list[dict[str, Any]] = []

        for step in intermediate_steps:
            if len(step) >= 2:
                agent_action, observation = step[0], step[1]
                actions.append(
                    {
                        "tool_name": getattr(agent_action, "tool", "unknown"),
                        "tool_input": getattr(agent_action, "tool_input", {}),
                        "tool_output": str(observation)[:500],
                        "status": "success",
                    }
                )
            else:
                actions.append(
                    {
                        "tool_name": "unknown",
                        "tool_input": {},
                        "tool_output": str(step),
                        "status": "error",
                    }
                )

        return actions

    def run(
        self,
        query: str,
        chat_history: Optional[list[dict[str, str]]] = None,
        context: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Run the agent on a user query.

        Attempts to use the ReAct agent with tools. If the agent fails,
        falls back to a standard RAG-only response.

        Args:
            query: The user's question or instruction.
            chat_history: Optional list of {role, content} history dicts.
            context: Optional pre-retrieved context to include in the query.

        Returns:
            Dict with keys:
                - answer (str): The generated response.
                - actions_taken (list[dict]): Tool actions performed.
                - sources (list[dict]): Retrieved source chunks.
                - confidence (float): Confidence score.
                - retrieval_time_ms (int): Retrieval timing.
                - generation_time_ms (int): Generation timing.
                - used_agent (bool): Whether the agent was used.
                - token_count (int): Estimated token count.
        """
        logger.info("KnowledgeAgent.run invoked: query=%s", query[:80])

        formatted_history = self._format_chat_history(chat_history)

        # Prepend retrieved context to the input if provided
        agent_input = query
        if context:
            agent_input = (
                f"## Retrieved Context\n{context}\n\n"
                f"## User Question\n{query}"
            )

        start_time = time.perf_counter()

        try:
            result = self.agent_executor.invoke(
                {
                    "input": agent_input,
                    "chat_history": formatted_history,
                }
            )

            generation_time_ms = int((time.perf_counter() - start_time) * 1000)

            answer = result.get("output", "")
            intermediate_steps = result.get("intermediate_steps", [])
            actions_taken = self._extract_actions(intermediate_steps)

            logger.info(
                "Agent completed: actions=%d, time=%dms",
                len(actions_taken),
                generation_time_ms,
            )

            return {
                "answer": answer,
                "actions_taken": actions_taken,
                "sources": [],
                "confidence": 0.8 if actions_taken else 0.5,
                "retrieval_time_ms": 0,
                "generation_time_ms": generation_time_ms,
                "used_agent": True,
                "token_count": max(1, len(answer) // 4),
            }

        except Exception as exc:
            logger.warning(
                "Agent execution failed, falling back to RAG: %s", exc
            )
            return self._fallback_to_rag(query, chat_history)

    def _fallback_to_rag(
        self,
        query: str,
        chat_history: Optional[list[dict[str, str]]] = None,
    ) -> dict[str, Any]:
        """
        Fallback to standard RAG chain when the agent fails.

        Args:
            query: The user's question.
            chat_history: Optional conversation history.

        Returns:
            RAG response dict augmented with agent-specific fields.
        """
        logger.info("Falling back to RAG-only for query: %s", query[:80])

        try:
            rag_result = self.rag_chain.generate(query, chat_history)

            return {
                "answer": rag_result["answer"],
                "actions_taken": [
                    {
                        "tool_name": "fallback",
                        "tool_input": {"reason": "Agent execution failed"},
                        "tool_output": "Fell back to RAG-only mode",
                        "status": "fallback",
                    }
                ],
                "sources": rag_result.get("sources", []),
                "confidence": rag_result.get("confidence", 0.0),
                "retrieval_time_ms": rag_result.get("retrieval_time_ms", 0),
                "generation_time_ms": rag_result.get("generation_time_ms", 0),
                "used_agent": False,
                "token_count": rag_result.get("token_count", 0),
            }

        except Exception:
            logger.exception("RAG fallback also failed")
            return {
                "answer": (
                    "I'm sorry, I encountered an error while processing your "
                    "request. Please try again later."
                ),
                "actions_taken": [
                    {
                        "tool_name": "error",
                        "tool_input": {},
                        "tool_output": "Both agent and RAG chain failed",
                        "status": "error",
                    }
                ],
                "sources": [],
                "confidence": 0.0,
                "retrieval_time_ms": 0,
                "generation_time_ms": 0,
                "used_agent": False,
                "token_count": 0,
            }
