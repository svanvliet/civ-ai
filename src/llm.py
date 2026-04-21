"""LLM integration module for Ollama-based chat with vision support."""

import base64
import io
import logging
from typing import Generator

import ollama
from PIL import Image

from src.config import Config, DEFAULT_CONFIG, ExpertiseLevel
from src.knowledge.rag import CivKnowledgeRAG
from src.prompts import assemble_system_prompt

logger = logging.getLogger(__name__)


class OllamaError(Exception):
    """Raised when Ollama is unreachable or returns an error."""


def check_ollama_health(host: str = "http://localhost:11434") -> bool:
    """Return True if Ollama is reachable."""
    try:
        client = ollama.Client(host=host)
        client.list()
        return True
    except Exception:
        return False


def ensure_model(model: str, host: str = "http://localhost:11434") -> None:
    """Pull *model* if it is not already available locally.

    Raises OllamaError if Ollama is unreachable.
    """
    if not check_ollama_health(host):
        raise OllamaError(f"Ollama is not reachable at {host}")

    client = ollama.Client(host=host)
    local_models = [m.model for m in client.list().models]

    # Check exact match or tag-less match (e.g. "qwen2.5vl:32b" matches "qwen2.5vl:32b")
    if model in local_models:
        logger.info(f"Model {model} is already available")
        return

    # Also check without the tag
    model_base = model.split(":")[0]
    for lm in local_models:
        if lm.startswith(model_base):
            logger.info(f"Model {model} matched local model {lm}")
            return

    logger.info(f"Pulling model {model} — this may take a while …")
    client.pull(model)
    logger.info(f"Model {model} pulled successfully")


def _image_to_bytes(image: Image.Image, fmt: str = "PNG") -> bytes:
    """Convert a PIL Image to raw bytes."""
    buf = io.BytesIO()
    image.save(buf, format=fmt)
    return buf.getvalue()


class ChatEngine:
    """Manages conversation history and LLM queries with vision + RAG."""

    def __init__(
        self,
        config: Config = DEFAULT_CONFIG,
        rag: CivKnowledgeRAG | None = None,
    ):
        self.config = config
        self.rag = rag
        self.client = ollama.Client(host=config.model.ollama_host)
        self.history: list[dict] = []  # list of {"role": ..., "content": ...}
        self._active_model = config.model.primary

    @property
    def active_model(self) -> str:
        return self._active_model

    @active_model.setter
    def active_model(self, model: str) -> None:
        self._active_model = model
        logger.info(f"Switched model to {model}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def chat(
        self,
        user_message: str,
        screenshot: Image.Image | None = None,
        expertise: ExpertiseLevel | None = None,
    ) -> Generator[str, None, None]:
        """Send a message and yield streamed response chunks.

        Args:
            user_message: The player's question / message.
            screenshot: Optional PIL Image of the current game window.
            expertise: Override the config-level expertise for this query.

        Yields:
            Incremental text chunks of the assistant response.
        """
        expertise = expertise or self.config.expertise_level

        # --- RAG retrieval (Layer 3) ---
        rag_context = ""
        if self.rag:
            try:
                results = self.rag.query(user_message, top_k=self.config.rag.top_k)
                rag_context = self.rag.format_context(results)
            except Exception as e:
                logger.warning(f"RAG retrieval failed: {e}")

        # --- Assemble system prompt ---
        system_prompt = assemble_system_prompt(expertise, rag_context)

        # --- Build user message with optional image ---
        user_content = user_message
        images: list[bytes] = []
        if screenshot is not None:
            images.append(_image_to_bytes(screenshot))

        # --- Build messages list ---
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(self.history)

        user_msg: dict = {"role": "user", "content": user_content}
        if images:
            user_msg["images"] = images
        messages.append(user_msg)

        # --- Stream from Ollama ---
        full_response = ""
        try:
            stream = self.client.chat(
                model=self._active_model,
                messages=messages,
                stream=True,
                options={
                    "temperature": self.config.model.temperature,
                    "num_ctx": self.config.model.context_length,
                },
            )
            for chunk in stream:
                token = chunk["message"]["content"]
                full_response += token
                yield token

        except Exception as e:
            error_msg = f"LLM error: {e}"
            logger.error(error_msg)
            yield f"\n\n⚠️ {error_msg}"
            return

        # --- Update history ---
        self.history.append({"role": "user", "content": user_content})
        self.history.append({"role": "assistant", "content": full_response})
        self._trim_history()

    def chat_sync(
        self,
        user_message: str,
        screenshot: Image.Image | None = None,
        expertise: ExpertiseLevel | None = None,
    ) -> str:
        """Non-streaming convenience wrapper — returns full response."""
        return "".join(self.chat(user_message, screenshot, expertise))

    def clear_history(self) -> None:
        """Reset conversation history."""
        self.history.clear()
        logger.info("Conversation history cleared")

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _trim_history(self, max_turns: int = 20) -> None:
        """Keep only the most recent *max_turns* user+assistant pairs."""
        # Each turn = 2 messages (user + assistant)
        max_messages = max_turns * 2
        if len(self.history) > max_messages:
            removed = len(self.history) - max_messages
            self.history = self.history[-max_messages:]
            logger.debug(f"Trimmed {removed} old messages from history")
