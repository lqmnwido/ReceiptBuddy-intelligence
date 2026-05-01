"""LLM interface — Ollama integration for local LLM inference."""
import json
import logging
from typing import Optional

import httpx

from common.config import ServiceSettings

logger = logging.getLogger("intelligence-service.llm")

settings = ServiceSettings()


class LLMService:
    """Interface to Ollama for LLM inference."""

    def __init__(self):
        self._base_url = settings.OLLAMA_URL.rstrip("/")
        self._model = settings.LLM_MODEL
        self._available = False
        self._client: Optional[httpx.AsyncClient] = None

    async def _ensure_client(self):
        if self._client is None:
            self._client = httpx.AsyncClient(base_url=self._base_url, timeout=120)

    async def _check_availability(self) -> bool:
        """Check if Ollama is running and the model is available."""
        try:
            await self._ensure_client()
            resp = await self._client.get("/api/tags", timeout=5)
            if resp.status_code == 200:
                models = resp.json().get("models", [])
                available_models = [m["name"] for m in models]
                # Check if our model (or a partial match) is present
                model_available = any(
                    self._model in m or m in self._model for m in available_models
                )
                if model_available:
                    self._available = True
                    logger.info(
                        f"✅ Ollama connected. Model '{self._model}' available. "
                        f"Available: {available_models}"
                    )
                else:
                    logger.warning(
                        f"Ollama running but model '{self._model}' not found. "
                        f"Available: {available_models}"
                    )
                return model_available
            logger.warning(f"Ollama returned status {resp.status_code}")
            return False
        except httpx.ConnectError:
            logger.warning(f"Ollama not reachable at {self._base_url}")
            return False
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
            return False

    async def is_available(self) -> bool:
        """Check if Ollama is available (lazy check on first call)."""
        if not self._available:
            self._available = await self._check_availability()
        return self._available

    async def generate(
        self, prompt: str, system: str = "", temperature: float = 0.1
    ) -> str:
        """Generate text using the LLM via Ollama."""
        await self._ensure_client()

        payload = {
            "model": self._model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "options": {
                "temperature": temperature,
            },
        }

        try:
            resp = await self._client.post("/api/generate", json=payload, timeout=120)
            if resp.status_code == 200:
                result = resp.json()
                return result.get("response", "").strip()
            else:
                error_detail = resp.text
                logger.error(f"Ollama generate failed ({resp.status_code}): {error_detail}")
                return f"⚠️ LLM error: {error_detail}"
        except httpx.TimeoutException:
            logger.error("Ollama request timed out after 120s")
            return "⚠️ The LLM took too long to respond. Please try again."
        except Exception as e:
            logger.error(f"Ollama generate error: {e}")
            return f"⚠️ LLM error: {e}"

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None


# Lazy singleton
_llm_instance: Optional[LLMService] = None


def llm() -> LLMService:
    global _llm_instance
    if _llm_instance is None:
        _llm_instance = LLMService()
    return _llm_instance
