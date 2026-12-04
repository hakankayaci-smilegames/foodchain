"""LLM providers without network: request shape and response parsing are checked with a fake httpx.post."""
import httpx
import pytest

from foodchain.rag import providers


class FakeResponse:
    def __init__(self, status: int, body: dict):
        self.status_code, self._body, self.text = status, body, str(body)

    def json(self):
        return self._body


@pytest.fixture
def calls(monkeypatch):
    class Calls(list):
        response = None

    seen = Calls()

    def fake_post(url, **kwargs):
        seen.append((url, kwargs))
        return seen.response

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    return seen


def test_gemini_sends_system_and_json_mode_and_skips_thought_parts(calls):
    calls.response = FakeResponse(200, {"candidates": [{"content": {"parts": [
        {"text": "düşünce", "thought": True},
        {"text": '{"sentences": [{"text": "Kayıtlarda bulunmadı.", "cites": ["F1"]}]}'}]}}]})
    provider = providers.get_provider("gemini")
    text = provider.complete("SİSTEM", "SORU")
    url, kwargs = calls[0]
    assert url.endswith("/models/gemini-4-hydrogen:generateContent")
    assert kwargs["headers"] == {"x-goog-api-key": "test-key"}
    assert "test-key" not in url
    assert kwargs["json"]["systemInstruction"]["parts"][0]["text"] == "SİSTEM"
    assert kwargs["json"]["contents"][0]["parts"][0]["text"] == "SORU"
    assert kwargs["json"]["generationConfig"]["responseMimeType"] == "application/json"
    assert "düşünce" not in text
    assert providers._extract_json(text)["sentences"][0]["cites"] == ["F1"]


def test_gemini_errors_are_provider_errors(calls):
    provider = providers.GeminiProvider()
    calls.response = FakeResponse(429, {"error": "quota"})
    with pytest.raises(providers.ProviderError, match="Gemini 429"):
        provider.complete("s", "u")
    calls.response = FakeResponse(200, {"promptFeedback": {"blockReason": "OTHER"}})
    with pytest.raises(providers.ProviderError, match="boş cevap"):
        provider.complete("s", "u")


def test_gemini_needs_a_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(providers.ProviderError):
        providers.GeminiProvider()
