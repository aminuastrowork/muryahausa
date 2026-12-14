from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import FileResponse

from app.core.config import Settings, get_settings
from app.core.security import verify_local_storage_token
from app.core.storage import MIME_TO_EXT, LocalDiskStorageService

router = APIRouter(prefix="/storage", tags=["storage"])

_EXT_TO_MEDIA = {
    ".webm": "audio/webm",
    ".ogg": "audio/ogg",
    ".wav": "audio/wav",
}


def _require_local_backend(settings: Settings) -> LocalDiskStorageService:
    if settings.storage_backend != "local":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Local storage endpoint is disabled when STORAGE_BACKEND != local",
        )
    return LocalDiskStorageService(settings)


@router.put("/local/{object_key:path}", status_code=status.HTTP_204_NO_CONTENT)
async def upload_local_clip(
    object_key: str,
    request: Request,
    expires: int = Query(...),
    sig: str = Query(...),
    ct: str = Query(default="audio/webm"),
    settings: Settings = Depends(get_settings),
) -> Response:
    backend = _require_local_backend(settings)
    if not verify_local_storage_token(
        object_key=object_key, method="PUT", expires_at=expires, signature=sig, settings=settings
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or expired upload signature")

    if ct.strip().lower() not in MIME_TO_EXT:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsupported audio MIME type")

    try:
        target = backend.resolve_safe_path(object_key)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    body = await request.body()
    if not body or len(body) > 10 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Audio clip must be between 1B and 10MB")

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/local/{object_key:path}")
async def download_local_clip(
    object_key: str,
    expires: int = Query(...),
    sig: str = Query(...),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    backend = _require_local_backend(settings)
    if not verify_local_storage_token(
        object_key=object_key, method="GET", expires_at=expires, signature=sig, settings=settings
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or expired playback signature")

    try:
        target = backend.resolve_safe_path(object_key)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not target.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio clip file not found")

    media_type = _EXT_TO_MEDIA.get(target.suffix.lower(), "application/octet-stream")
    return FileResponse(path=target, media_type=media_type)
