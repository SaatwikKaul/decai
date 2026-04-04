from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from src.api.server import create_api_app
from src.api.session_store import WorkspaceSessionStore
from tests.fakes import FakeJSONAdapter, FakeToolCallingChatModel


HERO_DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "hero_retail.csv"


def _build_test_client() -> TestClient:
    store = WorkspaceSessionStore(
        chat_model=FakeToolCallingChatModel(),
        llm_adapter=FakeJSONAdapter(),
        seed_csv_paths=[HERO_DATASET_PATH],
    )
    app = create_api_app(session_store=store)
    return TestClient(app)


def test_list_sessions_returns_seeded_backend_session() -> None:
    client = _build_test_client()

    response = client.get("/sessions")

    assert response.status_code == 200
    payload = response.json()
    assert payload["sessions"]
    assert payload["sessions"][0]["datasetName"] == "hero_retail.csv"


def test_list_sessions_can_start_empty_without_seed_data() -> None:
    app = create_api_app(
        session_store=WorkspaceSessionStore(
            chat_model=FakeToolCallingChatModel(),
            llm_adapter=FakeJSONAdapter(),
            seed_csv_paths=[],
        )
    )
    client = TestClient(app)

    response = client.get("/sessions")

    assert response.status_code == 200
    assert response.json() == {"sessions": []}


def test_get_workspace_returns_backend_workspace_envelope() -> None:
    client = _build_test_client()
    sessions = client.get("/sessions").json()["sessions"]

    response = client.get(f"/workspaces/{sessions[0]['id']}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["session"]["id"] == sessions[0]["id"]
    assert payload["sessions"]
    assert payload["workspace"]["session_id"] == sessions[0]["id"]
    assert payload["workspace"]["data_context"]["dataset_loaded"] is True


def test_post_message_returns_updated_workspace_state() -> None:
    client = _build_test_client()
    sessions = client.get("/sessions").json()["sessions"]
    session_id = sessions[0]["id"]

    response = client.post(
        f"/workspaces/{session_id}/messages",
        json={"content": "Summarize the dataset by region."},
    )

    assert response.status_code == 200
    payload = response.json()
    workspace = payload["workspace"]
    assert workspace["runtime"]["active_agent"] == "analysis"
    assert workspace["execution"]["query_results"]
    assert workspace["execution"]["evidence_tables"]
    assert workspace["execution"]["candidate_conclusion"]
    assert len(workspace["conversation"]["messages"]) >= 2


def test_create_session_from_csv_upload_returns_initialized_workspace() -> None:
    app = create_api_app(
        session_store=WorkspaceSessionStore(
            chat_model=FakeToolCallingChatModel(),
            llm_adapter=FakeJSONAdapter(),
            seed_csv_paths=[],
        )
    )
    client = TestClient(app)

    response = client.post(
        "/sessions",
        files={"file": ("hero_retail.csv", HERO_DATASET_PATH.read_bytes(), "text/csv")},
        data={"title": "Uploaded hero workspace"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["session"]["title"] == "Uploaded hero workspace"
    assert payload["workspace"]["data_context"]["dataset_loaded"] is True
    assert payload["workspace"]["input"]["uploaded_file_name"] == "hero_retail.csv"
    assert payload["sessions"][0]["title"] == "Uploaded hero workspace"
