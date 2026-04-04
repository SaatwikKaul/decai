from __future__ import annotations

import os
from pathlib import Path

import pytest

from src.llm.chat_model import (
    ChatModelError,
    ChatModelJSONAdapter,
    _load_repo_env_overrides,
    build_chat_model_bundle,
)


class _StaticResponse:
    def __init__(self, content: str) -> None:
        self.content = content


class _StaticChatModel:
    def __init__(self, content: str) -> None:
        self._content = content

    def invoke(self, messages, max_tokens=None):  # noqa: ANN001, ANN201
        return _StaticResponse(self._content)


def test_build_chat_model_bundle_requires_openai_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    _load_repo_env_overrides.cache_clear()
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("DECISION_COPILOT_MODEL_PROVIDER", "openai")
    monkeypatch.setenv("DECISION_COPILOT_API_MODEL", "gpt-4.1-mini")
    monkeypatch.setenv("DECISION_COPILOT_ENV_FILE", "/tmp/does-not-exist-decai.env")

    with pytest.raises(ChatModelError):
        build_chat_model_bundle()


def test_json_adapter_parses_model_json_payload() -> None:
    adapter = ChatModelJSONAdapter(
        _StaticChatModel('{"answer": "ok"}'),
        model_name="fake-api-model",
    )

    response = adapter.generate_json(
        system_prompt="Return JSON only.",
        user_prompt="Answer the test.",
    )

    assert response == {"answer": "ok"}


def test_repo_env_overrides_existing_shell_key(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("OPENAI_API_KEY=repo_key_value\n")

    _load_repo_env_overrides.cache_clear()
    monkeypatch.setenv("OPENAI_API_KEY", "shell_key_value")
    monkeypatch.setenv("DECISION_COPILOT_ENV_FILE", str(env_file))

    _load_repo_env_overrides()

    assert Path(os.getenv("DECISION_COPILOT_ENV_FILE", "")) == env_file
    assert os.getenv("OPENAI_API_KEY") == "repo_key_value"
