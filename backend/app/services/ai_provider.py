import base64
import json
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from app.config import get_settings


class AIProviderError(RuntimeError):
    """Raised when an AI provider call fails."""


def _encode_image_b64(image_path: str) -> Tuple[str, str]:
    path = Path(image_path)
    ext = path.suffix.lower()
    mime = "image/png" if ext == ".png" else "image/jpeg"
    data = base64.b64encode(path.read_bytes()).decode("utf-8")
    return data, mime


def _extract_json_block(raw_text: str) -> Dict[str, Any]:
    text = (raw_text or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return json.loads(text)


class BaseVisionCodeProvider(ABC):
    name: str = "base"
    is_demo_mode: bool = False

    @abstractmethod
    def analyze_image_json(
        self,
        image_path: str,
        prompt: str,
        schema: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Run multimodal vision analysis and return structured JSON."""

    @abstractmethod
    def generate_json(
        self,
        prompt: str,
        schema: Dict[str, Any],
        image_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run structured JSON generation (optionally multimodal)."""


class GeminiProvider(BaseVisionCodeProvider):
    name = "gemini"
    is_demo_mode = False

    def __init__(self, api_key: str, vision_model: str, code_model: str) -> None:
        from google import genai

        # attempts=1 prevents multi-minute sleep loops on 429 quota errors
        self.client = genai.Client(
            api_key=api_key,
            http_options={
                "timeout": 45_000,
                "retry_options": {"attempts": 1},
            },
        )
        self.vision_model = vision_model
        self.code_model = code_model

    def _thinking_config(self, model: str, heavy: bool = False) -> Dict[str, str]:
        if "gemini-4" in model:
            return {"thinking_level": "medium" if heavy else "low"}
        return {"thinking_level": "low" if heavy else "minimal"}

    def _run_interaction(
        self,
        primary_model: str,
        inputs: Any,
        schema: Dict[str, Any],
        heavy: bool,
    ) -> Dict[str, Any]:
        candidates = [primary_model]
        if primary_model != "gemini-3.1-flash-lite":
            candidates.append("gemini-3.1-flash-lite")

        last_exc: Optional[Exception] = None
        for idx, model_name in enumerate(candidates):
            for attempt in range(2):
                try:
                    interaction = self.client.interactions.create(
                        model=model_name,
                        input=inputs,
                        generation_config=self._thinking_config(model_name, heavy=heavy),
                        response_format={
                            "type": "text",
                            "mime_type": "application/json",
                            "schema": schema,
                        },
                        timeout=45.0,
                    )
                    return _extract_json_block(interaction.output_text or "{}")
                except Exception as exc:
                    last_exc = exc
                    msg = str(exc).lower()
                    is_transient = "503" in msg or "service_unavailable" in msg or "high demand" in msg
                    if is_transient and attempt == 0:
                        time.sleep(1.5)
                        continue
                    if is_transient and idx < len(candidates) - 1:
                        break  # try fallback model
                    raise
        raise last_exc or RuntimeError("Gemini call failed")

    def analyze_image_json(
        self,
        image_path: str,
        prompt: str,
        schema: Dict[str, Any],
    ) -> Dict[str, Any]:
        b64, mime = _encode_image_b64(image_path)
        inputs = [
            {"type": "image", "mime_type": mime, "data": b64},
            {"type": "text", "text": prompt},
        ]
        try:
            return self._run_interaction(self.vision_model, inputs, schema, heavy=True)
        except Exception as exc:
            raise AIProviderError(f"Gemini vision call failed: {exc}") from exc

    def generate_json(
        self,
        prompt: str,
        schema: Dict[str, Any],
        image_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        if image_path:
            b64, mime = _encode_image_b64(image_path)
            inputs: Any = [
                {"type": "image", "mime_type": mime, "data": b64},
                {"type": "text", "text": prompt},
            ]
            heavy = True
        else:
            inputs = prompt
            heavy = False

        try:
            return self._run_interaction(self.code_model, inputs, schema, heavy=heavy)
        except Exception as exc:
            raise AIProviderError(f"Gemini generation call failed: {exc}") from exc


class OpenAIProvider(BaseVisionCodeProvider):
    name = "openai"
    is_demo_mode = False

    def __init__(self, api_key: str, vision_model: str, code_model: str) -> None:
        from openai import OpenAI

        self.client = OpenAI(api_key=api_key, timeout=45.0, max_retries=0)
        self.vision_model = vision_model
        self.code_model = code_model

    def analyze_image_json(
        self,
        image_path: str,
        prompt: str,
        schema: Dict[str, Any],
    ) -> Dict[str, Any]:
        b64, mime = _encode_image_b64(image_path)
        try:
            resp = self.client.chat.completions.create(
                model=self.vision_model,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": "Return valid JSON matching the requested schema.",
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": f"{prompt}\n\nJSON Schema:\n{json.dumps(schema)}"},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:{mime};base64,{b64}"},
                            },
                        ],
                    },
                ],
                temperature=0.2,
            )
            return _extract_json_block(resp.choices[0].message.content or "{}")
        except Exception as exc:
            raise AIProviderError(f"OpenAI vision call failed: {exc}") from exc

    def generate_json(
        self,
        prompt: str,
        schema: Dict[str, Any],
        image_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        if image_path:
            return self.analyze_image_json(image_path, prompt, schema)
        try:
            resp = self.client.chat.completions.create(
                model=self.code_model,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": "Return valid JSON matching the requested schema.",
                    },
                    {
                        "role": "user",
                        "content": f"{prompt}\n\nJSON Schema:\n{json.dumps(schema)}",
                    },
                ],
                temperature=0.2,
            )
            return _extract_json_block(resp.choices[0].message.content or "{}")
        except Exception as exc:
            raise AIProviderError(f"OpenAI generation call failed: {exc}") from exc


class DemoProvider(BaseVisionCodeProvider):
    """
    Deterministic fallback used ONLY when no LLM API key is configured
    or when the user explicitly selects Demo Mode. Marked is_demo_mode=True.
    """

    name = "demo"
    is_demo_mode = True

    def analyze_image_json(
        self,
        image_path: str,
        prompt: str,
        schema: Dict[str, Any],
    ) -> Dict[str, Any]:
        return {}

    def generate_json(
        self,
        prompt: str,
        schema: Dict[str, Any],
        image_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        return {}


def resolve_provider(preferred: Optional[str] = None) -> BaseVisionCodeProvider:
    settings = get_settings()
    choice = (preferred or settings.DEFAULT_AI_PROVIDER or "gemini").lower()

    if choice == "demo":
        return DemoProvider()

    if choice == "gemini" and settings.GEMINI_API_KEY.strip():
        return GeminiProvider(
            api_key=settings.GEMINI_API_KEY.strip(),
            vision_model=settings.GEMINI_VISION_MODEL,
            code_model=settings.GEMINI_CODE_MODEL,
        )

    if choice == "openai" and settings.OPENAI_API_KEY.strip():
        return OpenAIProvider(
            api_key=settings.OPENAI_API_KEY.strip(),
            vision_model=settings.OPENAI_VISION_MODEL,
            code_model=settings.OPENAI_CODE_MODEL,
        )

    if settings.GEMINI_API_KEY.strip():
        return GeminiProvider(
            api_key=settings.GEMINI_API_KEY.strip(),
            vision_model=settings.GEMINI_VISION_MODEL,
            code_model=settings.GEMINI_CODE_MODEL,
        )

    if settings.OPENAI_API_KEY.strip():
        return OpenAIProvider(
            api_key=settings.OPENAI_API_KEY.strip(),
            vision_model=settings.OPENAI_VISION_MODEL,
            code_model=settings.OPENAI_CODE_MODEL,
        )

    return DemoProvider()