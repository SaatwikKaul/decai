from __future__ import annotations

import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from langchain.chat_models import init_chat_model


DEFAULT_API_MODEL = "gpt-4.1-mini"
DEFAULT_MODEL_PROVIDER = "openai"
MODEL_ENV_VAR = "DECISION_COPILOT_API_MODEL"
PROVIDER_ENV_VAR = "DECISION_COPILOT_MODEL_PROVIDER"
BASE_URL_ENV_VAR = "DECISION_COPILOT_API_BASE_URL"
OPENAI_API_KEY_ENV_VAR = "OPENAI_API_KEY"
ENV_FILE_ENV_VAR = "DECISION_COPILOT_ENV_FILE"


class ChatModelError(RuntimeError):
    """Raised when the API-backed chat model cannot be initialized or invoked."""


@dataclass(frozen=True)
class ChatModelConfig:
    model_name: str = DEFAULT_API_MODEL
    model_provider: str = DEFAULT_MODEL_PROVIDER
    base_url: str | None = None
    temperature: float = 0.0


def get_chat_model_config() -> ChatModelConfig:
    _load_repo_env_overrides()
    return ChatModelConfig(
        model_name=os.getenv(MODEL_ENV_VAR, DEFAULT_API_MODEL),
        model_provider=os.getenv(PROVIDER_ENV_VAR, DEFAULT_MODEL_PROVIDER),
        base_url=os.getenv(BASE_URL_ENV_VAR) or None,
    )


@lru_cache(maxsize=1)
def _load_repo_env_overrides() -> None:
    env_path = os.getenv(ENV_FILE_ENV_VAR)
    if env_path:
        candidate = Path(env_path).expanduser()
    else:
        candidate = Path(__file__).resolve().parents[2] / ".env"

    if not candidate.exists():
        return

    for raw_line in candidate.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue

        if (
            len(value) >= 2
            and value[0] == value[-1]
            and value[0] in {"'", '"'}
        ):
            value = value[1:-1]

        os.environ[key] = value


class ChatModelJSONAdapter:
    """Thin JSON/text helper around a LangChain chat model."""

    def __init__(self, chat_model: Any, *, model_name: str) -> None:
        self._chat_model = chat_model
        self.model_name = model_name

    def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
        callbacks: list[Any] | None = None,
    ) -> str:
        try:
            invoke_kwargs: dict[str, Any] = {}
            if callbacks:
                invoke_kwargs["config"] = {"callbacks": callbacks}
            response = self._chat_model.invoke(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=max_tokens,
                **invoke_kwargs,
            )
        except Exception as exc:  # pragma: no cover - provider/runtime dependent
            raise ChatModelError(
                f"Failed to invoke the API chat model `{self.model_name}`."
            ) from exc

        content = getattr(response, "content", "")
        if isinstance(content, str):
            return content.strip()
        if isinstance(content, list):
            text_parts: list[str] = []
            for item in content:
                if isinstance(item, str):
                    text_parts.append(item)
                elif isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(str(item.get("text", "")))
            return "\n".join(part for part in text_parts if part).strip()
        return str(content).strip()

    def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
        callbacks: list[Any] | None = None,
    ) -> dict[str, Any]:
        text = self.generate_text(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=max_tokens,
            callbacks=callbacks,
        )
        return self._parse_json(text)

    @staticmethod
    def _parse_json(text: str) -> dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            cleaned = cleaned.replace("json\n", "", 1).strip()

        for start_char, end_char in (("{", "}"), ("[", "]")):
            start_index = cleaned.find(start_char)
            end_index = cleaned.rfind(end_char)
            if start_index != -1 and end_index != -1 and end_index > start_index:
                candidate = cleaned[start_index : end_index + 1]
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
                raise ValueError("The API model returned JSON that was not an object.")

        raise ValueError("The API model did not return valid JSON.")


def get_default_chat_model() -> Any:
    return _build_chat_model(get_chat_model_config())


@lru_cache(maxsize=1)
def get_default_json_adapter() -> ChatModelJSONAdapter:
    config = get_chat_model_config()
    chat_model = _build_chat_model(config)
    return ChatModelJSONAdapter(chat_model, model_name=config.model_name)


def build_chat_model_bundle() -> tuple[Any, ChatModelJSONAdapter]:
    config = get_chat_model_config()
    chat_model = _build_chat_model(config)
    return chat_model, ChatModelJSONAdapter(chat_model, model_name=config.model_name)


def _build_chat_model(config: ChatModelConfig) -> Any:
    if config.model_provider == "openai" and not os.getenv(OPENAI_API_KEY_ENV_VAR):
        raise ChatModelError(
            "OPENAI_API_KEY is not set. Configure an API key before running the create_agent-based runtime."
        )

    try:
        kwargs: dict[str, Any] = {
            "temperature": config.temperature,
        }
        if config.base_url:
            kwargs["base_url"] = config.base_url
        return init_chat_model(
            model=config.model_name,
            model_provider=config.model_provider,
            **kwargs,
        )
    except ImportError as exc:  # pragma: no cover - depends on optional provider package
        raise ChatModelError(
            "The configured LangChain provider package is not installed. Run `python3 -m pip install -r requirements.txt`."
        ) from exc
    except Exception as exc:  # pragma: no cover - provider/runtime dependent
        raise ChatModelError(
            f"Failed to initialize the API chat model `{config.model_name}` via provider `{config.model_provider}`."
        ) from exc
