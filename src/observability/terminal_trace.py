from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.callbacks.usage import UsageMetadataCallbackHandler
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, LLMResult


TRACE_ENV_VAR = "DECISION_COPILOT_TERMINAL_TRACE"


def _trace_enabled() -> bool:
    raw = os.getenv(TRACE_ENV_VAR, "true").strip().lower()
    return raw not in {"0", "false", "no", "off"}


class TerminalTraceCallbackHandler(BaseCallbackHandler):
    """Print concise model/tool events to stdout for local debugging."""

    def __init__(self) -> None:
        super().__init__()
        self._llm_call_index = 0
        self._tool_call_index = 0

    def on_chat_model_start(
        self,
        serialized: dict[str, Any],
        messages: list[list[BaseMessage]],
        *,
        run_id,
        parent_run_id=None,
        tags=None,
        metadata=None,
        **kwargs: Any,
    ) -> Any:
        self._llm_call_index += 1
        model_name = (
            (metadata or {}).get("ls_model_name")
            or serialized.get("name")
            or serialized.get("id")
            or "chat_model"
        )
        prompt_preview = _render_message_preview(messages[-1] if messages else [])
        print(
            f"[decai][llm:{self._llm_call_index}:start] model={model_name} prompt={prompt_preview}",
            flush=True,
        )

    def on_llm_end(
        self,
        response: LLMResult,
        *,
        run_id,
        parent_run_id=None,
        tags=None,
        **kwargs: Any,
    ) -> Any:
        generation = None
        try:
            generation = response.generations[0][0]
        except IndexError:
            pass

        usage_metadata = None
        finish_reason = None
        if isinstance(generation, ChatGeneration):
            message = generation.message
            if isinstance(message, AIMessage):
                usage_metadata = message.usage_metadata
                finish_reason = message.response_metadata.get("finish_reason")

        if usage_metadata:
            print(
                "[decai][llm:end] "
                f"input_tokens={usage_metadata.get('input_tokens')} "
                f"output_tokens={usage_metadata.get('output_tokens')} "
                f"total_tokens={usage_metadata.get('total_tokens')} "
                f"finish_reason={finish_reason}",
                flush=True,
            )
        else:
            print(f"[decai][llm:end] finish_reason={finish_reason}", flush=True)

    def on_tool_start(
        self,
        serialized: dict[str, Any],
        input_str: str,
        *,
        run_id,
        parent_run_id=None,
        tags=None,
        metadata=None,
        inputs=None,
        **kwargs: Any,
    ) -> Any:
        self._tool_call_index += 1
        tool_name = serialized.get("name") or "tool"
        rendered_input = _truncate(input_str or str(inputs or ""))
        print(
            f"[decai][tool:{self._tool_call_index}:start] name={tool_name} input={rendered_input}",
            flush=True,
        )

    def on_tool_end(
        self,
        output: Any,
        *,
        run_id,
        parent_run_id=None,
        **kwargs: Any,
    ) -> Any:
        print(
            f"[decai][tool:end] output={_truncate(str(output))}",
            flush=True,
        )


@dataclass
class TerminalTraceSession:
    enabled: bool
    usage_handler: UsageMetadataCallbackHandler | None = None
    event_handler: TerminalTraceCallbackHandler | None = None
    callbacks: list[BaseCallbackHandler] = field(default_factory=list)

    @classmethod
    def create(cls) -> "TerminalTraceSession":
        if not _trace_enabled():
            return cls(enabled=False, callbacks=[])

        usage_handler = UsageMetadataCallbackHandler()
        event_handler = TerminalTraceCallbackHandler()
        return cls(
            enabled=True,
            usage_handler=usage_handler,
            event_handler=event_handler,
            callbacks=[event_handler, usage_handler],
        )

    def print_summary(self) -> None:
        if not self.enabled or self.usage_handler is None:
            return

        usage = self.usage_handler.usage_metadata
        if not usage:
            print("[decai][usage] No usage metadata was returned by the provider.", flush=True)
            return

        print("[decai][usage] Aggregate token usage by model:", flush=True)
        for model_name, metadata in usage.items():
            print(
                "  "
                f"{model_name}: input={metadata.get('input_tokens')} "
                f"output={metadata.get('output_tokens')} "
                f"total={metadata.get('total_tokens')}",
                flush=True,
            )


def _render_message_preview(messages: list[BaseMessage]) -> str:
    previews: list[str] = []
    for message in messages[-2:]:
        content = getattr(message, "content", "")
        previews.append(f"{getattr(message, 'type', 'message')}={_truncate(str(content))}")
    return " | ".join(previews) if previews else "n/a"


def _truncate(text: str, limit: int = 180) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3] + "..."
