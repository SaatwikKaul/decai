from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

from src.llm.local_provider import get_default_local_provider
from src.tools.data_loader import DataLoadingError, load_csv_bytes
from src.tools.profiling import profile_dataframe
from src.workflow.graph import run_workflow_shell
from src.workflow.state import WorkflowState


STATE_KEY = "workflow_state"
UPLOADED_FILE_BYTES_KEY = "uploaded_file_bytes"


class AppController:
    """Thin bridge between Streamlit session state and the local workflow shell."""

    def __init__(
        self,
        session_state: MutableMapping[str, Any],
        *,
        llm_provider: Any | None = None,
    ) -> None:
        self._session_state = session_state
        self._llm_provider = llm_provider or get_default_local_provider()
        self._ensure_state()

    def get_state(self) -> WorkflowState:
        raw_state = self._session_state.get(STATE_KEY)
        if isinstance(raw_state, WorkflowState):
            return raw_state
        if isinstance(raw_state, dict):
            state = WorkflowState.model_validate(raw_state)
            self._session_state[STATE_KEY] = state
            return state
        state = WorkflowState()
        self._session_state[STATE_KEY] = state
        return state

    def get_local_model_name(self) -> str:
        return getattr(self._llm_provider, "model_name", "local-model")

    def save_state(self, state: WorkflowState) -> WorkflowState:
        self._session_state[STATE_KEY] = state
        return state

    def sync_inputs(self, uploaded_file: Any | None, question: str) -> WorkflowState:
        state = self.get_state()
        previous_question = state.input.user_question

        state.input.user_question = question

        if uploaded_file is None:
            if state.input.uploaded_file_name is not None:
                self._session_state.pop(UPLOADED_FILE_BYTES_KEY, None)
                state.input.uploaded_file_name = None
                state.input.uploaded_file_size = None
                self._reset_dataset_context(state)
                state.stage_outputs = {}

            if question != previous_question:
                state.stage_outputs = {}

            return self.save_state(state)

        file_bytes = uploaded_file.getvalue()
        previous_bytes = self._session_state.get(UPLOADED_FILE_BYTES_KEY)
        file_changed = (
            previous_bytes != file_bytes
            or state.input.uploaded_file_name != uploaded_file.name
        )

        self._session_state[UPLOADED_FILE_BYTES_KEY] = file_bytes
        state.input.uploaded_file_name = uploaded_file.name
        state.input.uploaded_file_size = len(file_bytes)

        if file_changed:
            self._reset_dataset_context(state)
            state.stage_outputs = {}

        if question != previous_question:
            state.stage_outputs = {}

        return self.save_state(state)

    def ensure_dataset_profile(self) -> WorkflowState:
        state = self.get_state()

        if not state.input.uploaded_file_name:
            self._reset_dataset_context(state)
            return self.save_state(state)

        if (
            state.data_context.dataset_loaded
            and state.data_context.schema_summary is not None
            and state.data_context.dataset_profile is not None
            and state.data_context.load_error is None
        ):
            return state

        raw_bytes = self._session_state.get(UPLOADED_FILE_BYTES_KEY)
        if not isinstance(raw_bytes, (bytes, bytearray)):
            self._reset_dataset_context(state)
            state.data_context.load_error = (
                "The uploaded CSV is no longer available in session state. Re-upload the file."
            )
            return self.save_state(state)

        try:
            dataframe = load_csv_bytes(bytes(raw_bytes), file_name=state.input.uploaded_file_name)
            schema_summary, dataset_profile = profile_dataframe(dataframe)
        except DataLoadingError as exc:
            self._reset_dataset_context(state)
            state.data_context.load_error = str(exc)
            return self.save_state(state)

        state.data_context.dataset_loaded = True
        state.data_context.load_error = None
        state.data_context.schema_summary = schema_summary
        state.data_context.dataset_profile = dataset_profile
        return self.save_state(state)

    def run_workflow_shell(self) -> WorkflowState:
        state = self.ensure_dataset_profile()
        raw_bytes = self._session_state.get(UPLOADED_FILE_BYTES_KEY)
        dataset_bytes = bytes(raw_bytes) if isinstance(raw_bytes, (bytes, bytearray)) else None
        completed_state = run_workflow_shell(
            state,
            dataset_bytes=dataset_bytes,
            llm_provider=self._llm_provider,
        )
        return self.save_state(completed_state)

    def _ensure_state(self) -> None:
        if STATE_KEY not in self._session_state:
            self._session_state[STATE_KEY] = WorkflowState()

    @staticmethod
    def _reset_dataset_context(state: WorkflowState) -> None:
        state.data_context.dataset_loaded = False
        state.data_context.load_error = None
        state.data_context.schema_summary = None
        state.data_context.dataset_profile = None
