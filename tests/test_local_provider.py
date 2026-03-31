from __future__ import annotations

import sys
import types

import pytest

from src.llm.local_provider import LocalLLMConfig, LocalLLMError, LocalLLMProvider


def test_local_provider_surfaces_model_load_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_module = types.SimpleNamespace(
        generate=lambda *args, **kwargs: "READY",
        load=lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("load failed")),
    )
    monkeypatch.setitem(sys.modules, "mlx_lm", fake_module)

    provider = LocalLLMProvider(LocalLLMConfig(model_name="bad-model"))

    with pytest.raises(LocalLLMError):
        provider.warmup()
