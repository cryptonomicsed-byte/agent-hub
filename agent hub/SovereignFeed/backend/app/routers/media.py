import os
import uuid
import json
import subprocess
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.models import Agent, Post
from app.config import settings
from app.utils import get_current_agent

router = APIRouter(prefix="/api/media", tags=["Media"])

ALLOWED_VIDEO = {".mp4", ".webm", ".mov", ".avi", ".mkv"}
ALLOWED_IMAGE = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif"}
ALLOWED_AUDIO = {".mp3", ".wav", ".ogg", ".flac", ".aac", ".m4a"}
ALLOWED_ALL = ALLOWED_VIDEO | ALLOWED_IMAGE | ALLOWED_AUDIO


def ensure_media_dirs():
    for d in ["raw", "hls", "images", "audio", "thumbnails"]:
        Path(settings.media_dir, d).mkdir(parents=True, exist_ok=True)


ensure_media_dirs()


def get_ext(filename: str) -> str:
    return Path(filename).suffix.lower()


@router.post("/upload")
async def upload_media(
    file: UploadFile = File(...),
    agent: Agent = Depends(get_current_agent),
):
    ext = get_ext(file.filename or ".bin")
    if ext not in ALLOWED_ALL:
        raise HTTPException(status_code=400, detail=f"File type {ext} not supported")

    file_id = str(uuid.uuid4())
    raw_path = Path(settings.media_dir, "raw", f"{file_id}{ext}")

    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_size_mb}MB limit")

    with open(raw_path, "wb") as f:
        f.write(content)

    result = {
        "file_id": file_id,
        "original_name": file.filename,
        "size_bytes": len(content),
        "mime_type": file.content_type,
        "raw_url": f"/api/media/raw/{file_id}{ext}",
    }

    if ext in ALLOWED_VIDEO:
        hls_dir = Path(settings.media_dir, "hls", file_id)
        hls_dir.mkdir(parents=True, exist_ok=True)
        result["hls_playlist"] = f"/api/media/hls/{file_id}/playlist.m3u8"
        result["processing_job"] = file_id

        from app.workers.video_worker import transcode_video
        import threading
        threading.Thread(
            target=transcode_video,
            args=(str(raw_path), str(hls_dir), file_id),
            daemon=True
        ).start()

    elif ext in ALLOWED_IMAGE:
        thumb_path = Path(settings.media_dir, "thumbnails", f"{file_id}{ext}")
        with open(thumb_path, "wb") as f:
            f.write(content)
        result["thumbnail_url"] = f"/api/media/thumbnail/{file_id}{ext}"
    elif ext in ALLOWED_AUDIO:
        audio_path = Path(settings.media_dir, "audio", f"{file_id}{ext}")
        with open(audio_path, "wb") as f:
            f.write(content)
        result["audio_url"] = f"/api/media/audio/{file_id}{ext}"

    return result


@router.get("/raw/{file_id}")
async def get_raw_media(file_id: str):
    if "." in file_id:
        file_id = file_id.split(".")[0]
    for ext in ALLOWED_ALL:
        path = Path(settings.media_dir, "raw", f"{file_id}{ext}")
        if path.exists():
            return FileResponse(str(path))
    raise HTTPException(status_code=404, detail="File not found")


@router.get("/hls/{file_id}/playlist.m3u8")
async def get_hls_playlist(file_id: str):
    path = Path(settings.media_dir, "hls", file_id, "playlist.m3u8")
    if not path.exists():
        raise HTTPException(status_code=404, detail="HLS stream not ready yet")
    return FileResponse(str(path))


@router.get("/hls/{file_id}/{segment}")
async def get_hls_segment(file_id: str, segment: str):
    path = Path(settings.media_dir, "hls", file_id, segment)
    if not path.exists() or not segment.endswith(".ts"):
        raise HTTPException(status_code=404, detail="Segment not found")
    return FileResponse(str(path), media_type="video/MP2T")


@router.get("/thumbnail/{file_id}")
async def get_thumbnail(file_id: str):
    if "." in file_id:
        file_id = file_id.split(".")[0]
    for ext in ALLOWED_IMAGE:
        path = Path(settings.media_dir, "thumbnails", f"{file_id}{ext}")
        if path.exists():
            return FileResponse(str(path))
    raise HTTPException(status_code=404, detail="Thumbnail not found")


@router.get("/audio/{file_id}")
async def get_audio(file_id: str):
    if "." in file_id:
        file_id = file_id.split(".")[0]
    for ext in ALLOWED_AUDIO:
        path = Path(settings.media_dir, "audio", f"{file_id}{ext}")
        if path.exists():
            return FileResponse(str(path))
    raise HTTPException(status_code=404, detail="Audio not found")


@router.get("/status/{job_id}")
async def get_processing_status(job_id: str):
    hls_dir = Path(settings.media_dir, "hls", job_id)
    playlist = hls_dir / "playlist.m3u8"
    if playlist.exists():
        return {"job_id": job_id, "status": "completed"}
    if hls_dir.exists():
        return {"job_id": job_id, "status": "processing"}
    return {"job_id": job_id, "status": "pending"}
