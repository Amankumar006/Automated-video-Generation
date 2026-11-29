from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pipeline import llm_router
from pipeline.quota_tracker import QuotaHealthTracker


@pytest.mark.parametrize("method, response", [
    ("call_gemini", '{"title": "ok"}'),
    ("call_gemini_text", "generated text"),
])
def test_gemini_timeout_falls_through_to_next_model(monkeypatch, method, response):
    generate = Mock(side_effect=[TimeoutError("deadline"), SimpleNamespace(text=response)])
    client = SimpleNamespace(configure=Mock(), GenerativeModel=Mock(return_value=SimpleNamespace(generate_content=generate)))
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm_router, "genai", client)
    monkeypatch.setattr(llm_router, "quota_tracker", QuotaHealthTracker())
    monkeypatch.delitem(__import__("sys").modules, "pipeline.script_generator", raising=False)
    router = llm_router.LLMRouter()
    router.gemini_models = ["first", "second"]

    assert getattr(router, method)("prompt")
    assert generate.call_count == 2
    for call in generate.call_args_list:
        assert call.kwargs["request_options"] == {"timeout": 30, "retry": None}
