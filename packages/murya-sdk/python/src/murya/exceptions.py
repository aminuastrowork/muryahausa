class MuryaError(Exception):
    """Base exception for all MuryaHausa SDK errors."""


class MuryaAPIError(MuryaError):
    """Raised when the hosted MuryaHausa REST API returns an error response."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"Murya API error ({status_code}): {message}")
        self.status_code = status_code
        self.message = message


class MuryaDependencyError(MuryaError):
    """Raised when local inference extras (faster-whisper / onnxruntime) are missing."""
