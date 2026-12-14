from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import httpx

from murya.exceptions import MuryaAPIError, MuryaDependencyError, MuryaError

InferenceMode = Literal["hosted", "local"]


@dataclass(slots=True)
class TranscriptionResult:
    text: str
    dialect: str
    model: str
    confidence: float
    mode: InferenceMode


@dataclass(slots=True)
class SynthesisResult:
    audio_bytes: bytes
    content_type: str
    dialect: str
    model: str
    mode: InferenceMode


def _read_audio_bytes(audio: str | Path | bytes) -> bytes:
    if isinstance(audio, bytes):
        return audio
    path = Path(audio)
    if not path.is_file():
        raise FileNotFoundError(f"Audio file not found: {path}")
    return path.read_bytes()


class MuryaClient:
    """Unified client supporting hosted REST inference and local Faster-Whisper/ONNX fallback."""

    def __init__(
        self,
        *,
        base_url: str = "http://localhost:8000",
        api_key: str | None = None,
        timeout: float = 30.0,
        http_client: httpx.Client | None = None,
        local_asr_model_path: str | None = None,
        local_tts_model_path: str | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.local_asr_model_path = local_asr_model_path
        self.local_tts_model_path = local_tts_model_path
        self._owns_http = http_client is None
        self._http = http_client or httpx.Client(base_url=self.base_url, timeout=timeout)

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> MuryaClient:
        return self

    def __exit__(self, *_args: Any) -> None:
        self.close()

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def transcribe(
        self,
        audio: str | Path | bytes,
        *,
        dialect: str = "kano",
        mode: InferenceMode = "hosted",
        local_runner: Any | None = None,
    ) -> TranscriptionResult:
        """Transcribe Hausa/Engausa audio via hosted API or local Faster-Whisper/ONNX."""
        if mode == "hosted":
            raw_bytes = _read_audio_bytes(audio)
            payload = {
                "dialect": dialect,
                "audio_base64": base64.b64encode(raw_bytes).decode("ascii"),
            }
            response = self._http.post(
                f"{self.base_url}/v1/inference/transcribe",
                json=payload,
                headers=self._headers(),
            )
            if response.status_code >= 400:
                raise MuryaAPIError(response.status_code, response.text)
            data = response.json()
            return TranscriptionResult(
                text=data["text"],
                dialect=data["dialect"],
                model=data["model"],
                confidence=float(data.get("confidence", 0.0)),
                mode="hosted",
            )

        if mode == "local":
            return self._transcribe_local(audio, dialect=dialect, local_runner=local_runner)

        raise MuryaError(f"Unsupported inference mode: {mode}")

    def _transcribe_local(
        self,
        audio: str | Path | bytes,
        *,
        dialect: str,
        local_runner: Any | None = None,
    ) -> TranscriptionResult:
        if local_runner is not None:
            text = local_runner(audio, dialect)
            return TranscriptionResult(
                text=text,
                dialect=dialect,
                model="local-custom-runner",
                confidence=1.0,
                mode="local",
            )

        try:
            from faster_whisper import WhisperModel  # type: ignore[import-not-found]
        except ImportError as exc:
            raise MuryaDependencyError(
                "Local ASR requires the 'local' extra: pip install 'murya[local]'"
            ) from exc

        model_id = self.local_asr_model_path or "small"
        model = WhisperModel(model_id, device="cpu", compute_type="int8")
        source: Any = str(audio) if isinstance(audio, (str, Path)) else _read_audio_bytes(audio)
        segments, info = model.transcribe(source, language="ha")
        transcript = " ".join(seg.text.strip() for seg in segments).strip()
        return TranscriptionResult(
            text=transcript,
            dialect=dialect,
            model=f"faster-whisper:{model_id}",
            confidence=float(getattr(info, "language_probability", 0.0) or 0.0),
            mode="local",
        )

    def synthesize(
        self,
        text: str,
        *,
        dialect: str = "kano",
        mode: InferenceMode = "hosted",
        local_runner: Any | None = None,
    ) -> SynthesisResult:
        """Synthesize Hausa speech via hosted API or local ONNX runtime."""
        if mode == "hosted":
            response = self._http.post(
                f"{self.base_url}/v1/inference/synthesize",
                json={"text": text, "dialect": dialect},
                headers=self._headers(),
            )
            if response.status_code >= 400:
                raise MuryaAPIError(response.status_code, response.text)
            data = response.json()
            return SynthesisResult(
                audio_bytes=base64.b64decode(data["audio_base64"]),
                content_type=data["content_type"],
                dialect=data["dialect"],
                model=data["model"],
                mode="hosted",
            )

        if mode == "local":
            return self._synthesize_local(text, dialect=dialect, local_runner=local_runner)

        raise MuryaError(f"Unsupported inference mode: {mode}")

    def _synthesize_local(
        self,
        text: str,
        *,
        dialect: str,
        local_runner: Any | None = None,
    ) -> SynthesisResult:
        if local_runner is not None:
            audio_bytes = local_runner(text, dialect)
            return SynthesisResult(
                audio_bytes=audio_bytes,
                content_type="audio/wav",
                dialect=dialect,
                model="local-onnx-runner",
                mode="local",
            )

        try:
            import onnxruntime as ort  # type: ignore[import-not-found]
        except ImportError as exc:
            raise MuryaDependencyError(
                "Local TTS requires the 'local' extra: pip install 'murya[local]'"
            ) from exc

        if not self.local_tts_model_path:
            raise MuryaError(
                "local_tts_model_path must be configured for local ONNX TTS inference"
            )

        session = ort.InferenceSession(self.local_tts_model_path)
        _ = session.get_inputs()
        raise MuryaError(
            "Model-specific text-to-phoneme tokenizer is required by the configured ONNX graph"
        )


def transcribe(
    audio: str | Path | bytes,
    *,
    dialect: str = "kano",
    mode: InferenceMode = "hosted",
    base_url: str = "http://localhost:8000",
    api_key: str | None = None,
) -> TranscriptionResult:
    """Convenience function to transcribe audio with a managed MuryaClient."""
    with MuryaClient(base_url=base_url, api_key=api_key) as client:
        return client.transcribe(audio, dialect=dialect, mode=mode)


def synthesize(
    text: str,
    *,
    dialect: str = "kano",
    mode: InferenceMode = "hosted",
    base_url: str = "http://localhost:8000",
    api_key: str | None = None,
) -> SynthesisResult:
    """Convenience function to synthesize speech with a managed MuryaClient."""
    with MuryaClient(base_url=base_url, api_key=api_key) as client:
        return client.synthesize(text, dialect=dialect, mode=mode)
