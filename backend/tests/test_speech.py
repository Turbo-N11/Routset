from fastapi.testclient import TestClient

from app import main
from app.speech import SpeechUnavailable, _prepare_text

client = TestClient(main.app)


def test_prepare_text_expands_currency_and_symbols():
    english = _prepare_text("You keep ₹1,650/q with 3% spoilage.", "en")
    assert "1,650 rupees per quintal" in english
    assert "3 percent" in english
    assert "₹" not in english

    hindi = _prepare_text("आपको ₹1,650 मिलेंगे, 3% सड़न।", "hi")
    assert "1,650 रुपये" in hindi
    assert "3 प्रतिशत" in hindi


def test_speech_endpoint_returns_wav(monkeypatch):
    calls = []

    def fake_synthesize(text, language):
        calls.append((text, language))
        return b"RIFF" + b"\x00" * 40

    monkeypatch.setattr(main, "synthesize_speech", fake_synthesize)
    response = client.post(
        "/api/speech",
        json={"text": "नमस्ते किसान", "language": "hi"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/wav")
    assert response.content.startswith(b"RIFF")
    assert calls == [("नमस्ते किसान", "hi")]


def test_speech_endpoint_reports_unavailable(monkeypatch):
    def fake_synthesize(text, language):
        raise SpeechUnavailable("no engine")

    monkeypatch.setattr(main, "synthesize_speech", fake_synthesize)
    response = client.post("/api/speech", json={"text": "test", "language": "en"})
    assert response.status_code == 503
