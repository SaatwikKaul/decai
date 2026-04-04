from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any

from src.app.controller import AppController
from src.llm.chat_model import build_chat_model_bundle
from src.workflow.state import WorkflowState


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _isoformat(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


class MemoryUploadedFile:
    def __init__(self, *, name: str, content: bytes) -> None:
        self.name = name
        self._content = content

    def getvalue(self) -> bytes:
        return self._content


@dataclass
class WorkspaceSessionRecord:
    controller: AppController
    created_at: datetime = field(default_factory=_utc_now)
    last_updated_at: datetime = field(default_factory=_utc_now)
    fallback_title: str = "Analytical workspace"


class WorkspaceSessionStore:
    """In-process session registry for the thin HTTP backend."""

    def __init__(
        self,
        *,
        chat_model: Any | None = None,
        llm_adapter: Any | None = None,
        seed_csv_paths: list[Path] | None = None,
    ) -> None:
        self._chat_model = chat_model
        self._llm_adapter = llm_adapter
        self._seed_csv_paths = seed_csv_paths or []
        self._sessions: dict[str, WorkspaceSessionRecord] = {}
        self._lock = RLock()

    def list_session_summaries(self) -> list[dict[str, Any]]:
        self._ensure_seeded()
        with self._lock:
            ordered = sorted(
                self._sessions.items(),
                key=lambda item: item[1].last_updated_at,
                reverse=True,
            )
            return [
                self._build_session_summary(session_id, record)
                for session_id, record in ordered
            ]

    def get_workspace_response(self, session_id: str) -> dict[str, Any] | None:
        self._ensure_seeded()
        with self._lock:
            record = self._sessions.get(session_id)
            if record is None:
                return None
            return self._build_workspace_response(session_id, record)

    def submit_message(self, session_id: str, content: str) -> dict[str, Any] | None:
        self._ensure_seeded()
        with self._lock:
            record = self._sessions.get(session_id)
            if record is None:
                return None

            record.controller.submit_user_message(content)
            record.last_updated_at = _utc_now()
            return self._build_workspace_response(session_id, record)

    def create_session_from_upload(
        self,
        *,
        file_name: str,
        content: bytes,
        title: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            controller = self._build_controller()
            uploaded_file = MemoryUploadedFile(name=file_name, content=content)
            controller.sync_uploaded_file(uploaded_file)
            state = controller.ensure_dataset_profile()
            if state.data_context.load_error:
                raise ValueError(state.data_context.load_error)

            record = WorkspaceSessionRecord(
                controller=controller,
                fallback_title=(title or f"{Path(file_name).stem.replace('_', ' ').title()} workspace"),
                last_updated_at=_utc_now(),
            )
            self._sessions[state.session_id] = record
            return self._build_workspace_response(state.session_id, record)

    def _ensure_seeded(self) -> None:
        with self._lock:
            if self._sessions:
                return

            for seed_path in self._seed_csv_paths:
                if not seed_path.exists():
                    continue
                self._create_seeded_session(seed_path)

    def _create_seeded_session(self, csv_path: Path) -> None:
        controller = self._build_controller()
        uploaded_file = MemoryUploadedFile(name=csv_path.name, content=csv_path.read_bytes())
        controller.sync_uploaded_file(uploaded_file)
        controller.ensure_dataset_profile()
        state = controller.get_state()
        self._sessions[state.session_id] = WorkspaceSessionRecord(
            controller=controller,
            fallback_title=f"{csv_path.stem.replace('_', ' ').title()} workspace",
        )

    def _build_controller(self) -> AppController:
        chat_model = self._chat_model
        llm_adapter = self._llm_adapter
        if chat_model is None or llm_adapter is None:
            chat_model, llm_adapter = build_chat_model_bundle()
        return AppController({}, chat_model=chat_model, llm_adapter=llm_adapter)

    def _build_session_summary(
        self,
        session_id: str,
        record: WorkspaceSessionRecord,
    ) -> dict[str, Any]:
        state = record.controller.get_state()
        title = _derive_session_title(state, fallback=record.fallback_title)
        return {
            "id": session_id,
            "title": title,
            "datasetName": state.input.uploaded_file_name or "local.csv",
            "lastUpdated": _isoformat(record.last_updated_at),
            "unread": False,
        }

    def _build_workspace_response(
        self,
        session_id: str,
        record: WorkspaceSessionRecord,
    ) -> dict[str, Any]:
        state = record.controller.get_state()
        session_summary = self._build_session_summary(session_id, record)
        return {
            "session": session_summary,
            "sessions": self.list_session_summaries(),
            "workspace": state.model_dump(mode="json"),
        }


def _derive_session_title(state: WorkflowState, *, fallback: str) -> str:
    for message in state.conversation.messages:
        if message.role == "user":
            trimmed = message.content.strip()
            if trimmed:
                return trimmed[:56] + ("..." if len(trimmed) > 56 else "")
    question = state.input.user_question.strip()
    if question:
        return question[:56] + ("..." if len(question) > 56 else "")
    return fallback
