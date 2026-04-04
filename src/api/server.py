from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.api.session_store import WorkspaceSessionStore


DEFAULT_ALLOWED_ORIGINS = [
    "http://127.0.0.1:3000",
    "http://localhost:3000",
]


class MessageRequest(BaseModel):
    content: str


def create_api_app(*, session_store: WorkspaceSessionStore | None = None) -> FastAPI:
    app = FastAPI(
        title="Decision Intelligence Copilot Backend",
        version="0.1.0",
    )

    allowed_origins = _get_allowed_origins()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    store = session_store or WorkspaceSessionStore()
    app.state.workspace_session_store = store

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/sessions")
    def list_sessions() -> dict[str, Any]:
        return {"sessions": store.list_session_summaries()}

    @app.post("/sessions")
    async def create_session(
        file: UploadFile = File(...),
        title: str | None = Form(None),
    ) -> dict[str, Any]:
        if not file.filename:
            raise HTTPException(status_code=400, detail="A CSV file is required")
        if not file.filename.lower().endswith(".csv"):
            raise HTTPException(status_code=400, detail="Only CSV uploads are supported")

        try:
            payload = store.create_session_from_upload(
                file_name=file.filename,
                content=await file.read(),
                title=title,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        return payload

    @app.get("/workspaces/{session_id}")
    def get_workspace(session_id: str) -> dict[str, Any]:
        payload = store.get_workspace_response(session_id)
        if payload is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        return payload

    @app.post("/workspaces/{session_id}/messages")
    def post_message(session_id: str, request: MessageRequest) -> dict[str, Any]:
        content = request.content.strip()
        if not content:
            raise HTTPException(status_code=400, detail="Message content is required")

        payload = store.submit_message(session_id, content)
        if payload is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        return payload

    return app


def _get_allowed_origins() -> list[str]:
    raw = os.getenv("DECISION_COPILOT_FRONTEND_ORIGINS", "").strip()
    if not raw:
        return DEFAULT_ALLOWED_ORIGINS
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


app = create_api_app()
