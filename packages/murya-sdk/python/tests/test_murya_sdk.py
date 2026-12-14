import base64
import json

import httpx
import pytest

from murya import MuryaAPIError, MuryaClient, MuryaDependencyError


def test_hosted_transcribe_and_synthesize() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/inference/transcribe":
            body = json.loads(request.content.decode("utf-8"))
            assert body["dialect"] == "kano"
            assert base64.b64decode(body["audio_base64"]) == b"fake-opus-bytes"
            return httpx.Response(
                200,
                json={
                    "text": "Ina kwana?",
                    "dialect": "kano",
                    "model": "murya-whisper-small-hausa",
                    "confidence": 0.94,
                },
            )
        if request.url.path == "/v1/inference/synthesize":
            wav = base64.b64encode(b"RIFFWAVE").decode("ascii")
            return httpx.Response(
                200,
                json={
                    "audio_base64": wav,
                    "content_type": "audio/wav",
                    "dialect": "engausa",
                    "model": "murya-piper-hausa",
                },
            )
        return httpx.Response(404, json={"detail": "Not found"})

    http_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://api.local")
    client = MuryaClient(base_url="http://api.local", http_client=http_client)

    asr = client.transcribe(b"fake-opus-bytes", dialect="kano", mode="hosted")
    assert asr.text == "Ina kwana?"
    assert asr.confidence == 0.94
    assert asr.mode == "hosted"

    tts = client.synthesize("Barka da zuwa", dialect="engausa", mode="hosted")
    assert tts.audio_bytes == b"RIFFWAVE"
    assert tts.content_type == "audio/wav"
    assert tts.mode == "hosted"


def test_hosted_api_error_raises_murya_api_error() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="Service unavailable")

    http_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://api.local")
    client = MuryaClient(base_url="http://api.local", http_client=http_client)

    with pytest.raises(MuryaAPIError) as exc_info:
        client.transcribe(b"audio", mode="hosted")
    assert exc_info.value.status_code == 503


def test_local_mode_custom_runner_and_missing_dependency_error() -> None:
    client = MuryaClient()

    asr = client.transcribe(
        b"audio",
        dialect="sokoto",
        mode="local",
        local_runner=lambda _audio, dialect: f"[{dialect}] Ina wuni?",
    )
    assert asr.text == "[sokoto] Ina wuni?"
    assert asr.mode == "local"

    tts = client.synthesize(
        "Nagode",
        dialect="zaria",
        mode="local",
        local_runner=lambda _text, _dialect: b"RIFFLOCAL",
    )
    assert tts.audio_bytes == b"RIFFLOCAL"

    with pytest.raises(MuryaDependencyError):
        client.transcribe(b"audio", mode="local")
