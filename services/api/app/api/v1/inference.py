import base64

from fastapi import APIRouter

from app.models import Dialect
from app.schemas.v1 import (
    SynthesizeRequest,
    SynthesizeResponse,
    TranscribeRequest,
    TranscribeResponse,
)

router = APIRouter(prefix="/inference", tags=["inference"])

SAMPLE_TRANSCRIPTS: dict[Dialect, str] = {
    Dialect.KANO: "Ina kwana, ya aiki da gajiyar hanya?",
    Dialect.SOKOTO: "Yau garin ya yi sanyi sosai da safe.",
    Dialect.ZARIA: "Don Allah ka turo mini sakon idan ka iso gida.",
    Dialect.BAUCHI: "Damina ta fara sauka, manoma sun fara shirin shuka.",
    Dialect.ENGAUSA: "Ka duba balance dinka kafin ka yi transfer din.",
}


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(payload: TranscribeRequest) -> TranscribeResponse:
    """Hosted ASR endpoint contract (baseline adapter until fine-tuned model weights are mounted)."""
    return TranscribeResponse(
        text=SAMPLE_TRANSCRIPTS.get(payload.dialect, SAMPLE_TRANSCRIPTS[Dialect.KANO]),
        dialect=payload.dialect,
        model="murya-whisper-small-hausa-stub",
        confidence=0.85,
    )


@router.post("/synthesize", response_model=SynthesizeResponse)
async def synthesize_speech(payload: SynthesizeRequest) -> SynthesizeResponse:
    """Hosted TTS endpoint contract returning a minimal valid WAV header placeholder."""
    # 44-byte silent PCM WAV header so clients receive a structurally valid audio payload.
    silent_wav = (
        b"RIFF$\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00"
        b"\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
    )
    encoded = base64.b64encode(silent_wav).decode("ascii")
    return SynthesizeResponse(
        audio_base64=encoded,
        content_type="audio/wav",
        dialect=payload.dialect,
        model="murya-piper-hausa-stub",
    )
