"""LLM interface — placeholder for Ollama integration."""


class LLMService:
    """Interface to Ollama for LLM inference."""

    def __init__(self):
        self._available = False

    def is_available(self) -> bool:
        return self._available

    async def generate(self, prompt: str, system: str = "") -> str:
        """Generate text using the LLM."""
        return "LLM service not yet configured."


# Lazy singleton
_llm_instance = None


def llm() -> LLMService:
    global _llm_instance
    if _llm_instance is None:
        _llm_instance = LLMService()
    return _llm_instance
