"""AI Business Chat — RAG over business data (placeholder)."""
from typing import Optional


class BusinessChat:
    """RAG chat over business data using Ollama + Qdrant.

    This is a placeholder. Full implementation requires:
    - Ollama running with LLaMA 3.3 and nomic-embed-text
    - Qdrant vector database running
    """

    def __init__(self):
        self._available = False

    async def answer(self, query: str, context: str = "") -> dict:
        """Answer a business question using RAG."""
        return {
            "answer": f"Based on your business data:\n\n{context}\n\n"
                      f"I'm a placeholder response. Full RAG chat requires Ollama and Qdrant.",
            "context_used": bool(context),
        }

    async def index_document(self, doc_id: str, text: str, metadata: Optional[dict] = None):
        """Index a document into Qdrant for RAG."""
        pass

    def is_available(self) -> bool:
        return self._available


# Lazy singleton
_chat_instance: Optional[BusinessChat] = None


def get_business_chat() -> BusinessChat:
    global _chat_instance
    if _chat_instance is None:
        _chat_instance = BusinessChat()
    return _chat_instance
