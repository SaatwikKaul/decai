from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any


DEFAULT_LOCAL_MODEL = "mlx-community/Qwen2.5-3B-Instruct-4bit"
FALLBACK_LOCAL_MODEL = "mlx-community/Qwen2.5-1.5B-Instruct-4bit"
MODEL_ENV_VAR = "DECISION_COPILOT_LOCAL_MODEL"
CACHE_ENV_VAR = "DECISION_COPILOT_MODEL_CACHE"


class LocalLLMError(RuntimeError):
    """Raised when the local MLX model cannot be initialized or invoked."""


@dataclass(frozen=True)
class LocalLLMConfig:
    model_name: str = DEFAULT_LOCAL_MODEL
    cache_dir: str | None = None
    max_tokens: int = 512


def get_local_llm_config() -> LocalLLMConfig:
    return LocalLLMConfig(
        model_name=os.getenv(MODEL_ENV_VAR, DEFAULT_LOCAL_MODEL),
        cache_dir=os.getenv(CACHE_ENV_VAR) or None,
    )


class LocalLLMProvider:
    """Thin lazy-loading MLX provider for local Apple Silicon inference."""

    def __init__(self, config: LocalLLMConfig | None = None) -> None:
        self.config = config or get_local_llm_config()
        self._model: Any | None = None
        self._tokenizer: Any | None = None
        self._generate: Any | None = None

    @property
    def model_name(self) -> str:
        return self.config.model_name

    def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
    ) -> str:
        self._ensure_loaded()

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        prompt = self._tokenizer.apply_chat_template(
            messages,
            add_generation_prompt=True,
        )

        text = self._generate(
            self._model,
            self._tokenizer,
            prompt=prompt,
            verbose=False,
            max_tokens=max_tokens or self.config.max_tokens,
        )
        return text.strip()

    def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        text = self.generate_text(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=max_tokens,
        )
        return self._parse_json(text)

    def warmup(self, prompt: str = "Reply with READY only.") -> str:
        return self.generate_text(
            system_prompt="You are a helpful local model health check.",
            user_prompt=prompt,
            max_tokens=32,
        )

    def _ensure_loaded(self) -> None:
        if self._model is not None and self._tokenizer is not None and self._generate is not None:
            return

        if self.config.cache_dir:
            os.environ.setdefault("HF_HOME", self.config.cache_dir)
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

        try:
            from mlx_lm import generate, load
        except ImportError as exc:  # pragma: no cover - depends on optional local package
            raise LocalLLMError(
                "The local MLX runtime is not installed. Run `python3 -m pip install -r requirements.txt`."
            ) from exc

        try:
            model, tokenizer = load(self.config.model_name)
        except Exception as exc:  # pragma: no cover - runtime/network dependent
            raise LocalLLMError(
                "Failed to initialize the local model "
                f"`{self.config.model_name}`. On first run the model must be downloaded locally. "
                "You can warm it up with `python3 -m src.llm.local_provider --warmup`."
            ) from exc

        self._model = model
        self._tokenizer = tokenizer
        self._generate = generate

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
                raise ValueError("The local model returned JSON that was not an object.")

        raise ValueError("The local model did not return valid JSON.")


@lru_cache(maxsize=1)
def get_default_local_provider() -> LocalLLMProvider:
    return LocalLLMProvider()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Warm up the local MLX model for Decision Intelligence Copilot.")
    parser.add_argument("--model", default=os.getenv(MODEL_ENV_VAR, DEFAULT_LOCAL_MODEL))
    parser.add_argument("--cache-dir", default=os.getenv(CACHE_ENV_VAR))
    parser.add_argument("--prompt", default="Reply with READY only.")
    parser.add_argument("--warmup", action="store_true", help="Load the local model and run a tiny health check.")
    return parser


def main() -> int:
    args = _build_parser().parse_args()
    provider = LocalLLMProvider(
        LocalLLMConfig(
            model_name=args.model,
            cache_dir=args.cache_dir,
        )
    )

    if not args.warmup:
        print(f"Configured local model: {provider.model_name}")
        print(f"Default fallback model: {FALLBACK_LOCAL_MODEL}")
        return 0

    try:
        print(provider.warmup(prompt=args.prompt))
    except LocalLLMError as exc:
        print(str(exc))
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
