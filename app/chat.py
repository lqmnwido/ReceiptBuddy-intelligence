"""AI Business Chat — RAG over business data using Ollama + Gemma 4."""
import logging
from typing import Optional

from services.intelligence.app.llm import llm

logger = logging.getLogger("intelligence-service.chat")

# System prompt that instructs the model to reason step-by-step
SYSTEM_PROMPT = """You are ReceiptBuddy AI, a helpful business assistant. You answer questions about a company's business data.

You have access to live business context such as expenses, employees, attendance, inventory, and leave requests.

Follow these rules:
1. THINK step by step — reason about the data before answering.
2. If the user's question relates to the provided context, use that data to answer.
3. Be specific — include numbers, amounts, percentages where relevant.
4. If the context doesn't contain the information needed, say so clearly.
5. Be concise but thorough. Use natural, conversational language.
6. Format numbers in Malaysian Ringgit (RM) where applicable.
7. Never mention "Ollama", "Qdrant", "RAG", or "LLM" in your response. Just answer naturally."""


class BusinessChat:
    """RAG chat over business data using Ollama + Gemma 4."""

    def __init__(self):
        self._llm = llm()

    async def answer(self, query: str, context: str = "") -> dict:
        """Answer a business question by reasoning over the context with the LLM."""
        # Build the user prompt with context and question
        if context:
            user_prompt = f"""Here is the current business data:

{context}

User question: {query}

Think step by step about what the data shows, then answer the question clearly."""
        else:
            user_prompt = f"""No specific business data is available right now.

User question: {query}

Answer the question based on what you know, and note that current business data is not available."""

        # Try to use the LLM
        try:
            available = await self._llm.is_available()
            if available:
                answer_text = await self._llm.generate(
                    prompt=user_prompt,
                    system=SYSTEM_PROMPT,
                    temperature=0.1,
                )
                return {
                    "answer": answer_text,
                    "context_used": bool(context),
                }
            else:
                logger.warning("LLM not available, using context-based fallback")
                return self._context_fallback(query, context)
        except Exception as e:
            logger.error(f"LLM error in chat: {e}")
            return self._context_fallback(query, context)

    def _context_fallback(self, query: str, context: str) -> dict:
        """Fallback when LLM is unavailable — return context summary."""
        if context:
            return {
                "answer": f"Based on your business data:\n\n{context}\n\n"
                          f"I'm a lightweight response (AI service is still loading). "
                          f"Full RAG chat requires Ollama and Gemma 4 running.",
                "context_used": True,
            }
        return {
            "answer": "I'm unable to answer right now because the AI service is not available. "
                       "Please ensure Ollama is running with Gemma 4 loaded.",
            "context_used": False,
        }

    def is_available(self) -> bool:
        return self._llm.is_available()


# Lazy singleton
_chat_instance: Optional[BusinessChat] = None


def get_business_chat() -> BusinessChat:
    global _chat_instance
    if _chat_instance is None:
        _chat_instance = BusinessChat()
    return _chat_instance
