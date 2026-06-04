from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate
from django.conf import settings
import json

def get_llm():
    base_url = getattr(settings, 'OLLAMA_BASE_URL', 'http://ollama:11434')
    model = getattr(settings, 'OLLAMA_MODEL', 'llama3')
    return ChatOllama(model=model, base_url=base_url, format="json")

class FaithfulnessMetric:
    """Measures if the answer is grounded in the retrieved context."""
    def evaluate(self, answer: str, context: str) -> float:
        llm = get_llm()
        prompt = PromptTemplate.from_template("""
        Given the following CONTEXT and ANSWER, evaluate whether the ANSWER is completely faithful and grounded in the CONTEXT.
        Extract a list of claims from the ANSWER. For each claim, check if it can be inferred from the CONTEXT.
        
        CONTEXT: {context}
        ANSWER: {answer}
        
        Respond with a JSON object with a single key 'score' containing a float between 0.0 and 1.0 (where 1.0 is fully faithful).
        """)
        try:
            result = llm.invoke(prompt.format(context=context, answer=answer))
            data = json.loads(result.content)
            return float(data.get('score', 0.0))
        except Exception as e:
            print(f"Faithfulness eval error: {e}")
            return 0.0

class RelevancyMetric:
    """Measures if the answer is relevant to the question."""
    def evaluate(self, question: str, answer: str) -> float:
        llm = get_llm()
        prompt = PromptTemplate.from_template("""
        Given the QUESTION and the ANSWER, evaluate how relevant the ANSWER is to the QUESTION.
        
        QUESTION: {question}
        ANSWER: {answer}
        
        Respond with a JSON object with a single key 'score' containing a float between 0.0 and 1.0 (where 1.0 is highly relevant).
        """)
        try:
            result = llm.invoke(prompt.format(question=question, answer=answer))
            data = json.loads(result.content)
            return float(data.get('score', 0.0))
        except Exception:
            return 0.0

class HallucinationMetric:
    """Detects hallucinated content not present in context."""
    def evaluate(self, answer: str, context: str) -> float:
        # Inverse of faithfulness basically, but focuses on detecting made up facts
        llm = get_llm()
        prompt = PromptTemplate.from_template("""
        Does the following ANSWER contain any facts, figures, or claims that are NOT present in the CONTEXT?
        
        CONTEXT: {context}
        ANSWER: {answer}
        
        Respond with a JSON object with a single key 'hallucination_score' containing a float between 0.0 and 1.0. 
        0.0 means no hallucinations (all facts are in context). 1.0 means completely hallucinated.
        """)
        try:
            result = llm.invoke(prompt.format(context=context, answer=answer))
            data = json.loads(result.content)
            return float(data.get('hallucination_score', 0.0))
        except Exception:
            return 0.0

class ContextPrecisionMetric:
    """Measures if retrieved chunks are relevant to the question."""
    def evaluate(self, question: str, context: str) -> float:
        llm = get_llm()
        prompt = PromptTemplate.from_template("""
        Given the QUESTION and the retrieved CONTEXT, evaluate if the CONTEXT contains the necessary information to answer the QUESTION.
        
        QUESTION: {question}
        CONTEXT: {context}
        
        Respond with a JSON object with a single key 'score' containing a float between 0.0 and 1.0.
        """)
        try:
            result = llm.invoke(prompt.format(question=question, context=context))
            data = json.loads(result.content)
            return float(data.get('score', 0.0))
        except Exception:
            return 0.0

def evaluate_response(question, answer, context, expected_answer=None):
    faith = FaithfulnessMetric().evaluate(answer, context)
    rel = RelevancyMetric().evaluate(question, answer)
    hal = HallucinationMetric().evaluate(answer, context)
    prec = ContextPrecisionMetric().evaluate(question, context)
    
    return {
        "faithfulness": faith,
        "relevancy": rel,
        "hallucination": hal,
        "context_precision": prec
    }
