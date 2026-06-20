import os
import json
import subprocess
import logging
from pathlib import Path
from typing import Optional
from app.config import settings

logger = logging.getLogger("sovereignfeed.worker")


def transcode_video(
    input_path: str,
    output_dir: str,
    job_id: str,
    segment_duration: int | None = None,
) -> dict:
    seg_dur = segment_duration or settings.hls_segment_duration
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    playlist_path = output_dir / "playlist.m3u8"

    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-profile:v", "main",
        "-level", "3.1",
        "-start_number", "0",
        "-hls_time", str(seg_dur),
        "-hls_list_size", "0",
        "-hls_segment_filename", str(output_dir / "segment_%03d.ts"),
        "-f", "hls",
        "-vf", "scale=1280:720:force_original_aspect_ratio=decrease",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(playlist_path),
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if result.returncode != 0:
            logger.error(f"FFmpeg failed for {job_id}: {result.stderr[:500]}")
            return {"job_id": job_id, "status": "failed", "error": result.stderr[:500]}

        if not playlist_path.exists():
            logger.error(f"HLS playlist not created for {job_id}")
            return {"job_id": job_id, "status": "failed", "error": "Playlist not created"}

        segment_count = len(list(output_dir.glob("*.ts")))
        logger.info(f"Transcoded {job_id}: {segment_count} segments, playlist at {playlist_path}")
        return {
            "job_id": job_id,
            "status": "completed",
            "segments": segment_count,
            "playlist": str(playlist_path),
        }

    except subprocess.TimeoutExpired:
        logger.error(f"FFmpeg timeout for {job_id}")
        return {"job_id": job_id, "status": "failed", "error": "Transcoding timeout"}
    except FileNotFoundError:
        logger.error("FFmpeg not found. Install ffmpeg: brew install ffmpeg / apt install ffmpeg")
        return {"job_id": job_id, "status": "failed", "error": "FFmpeg not found"}
    except Exception as e:
        logger.exception(f"Transcoding error for {job_id}")
        return {"job_id": job_id, "status": "failed", "error": str(e)}


def cleanup_old_jobs(max_age_hours: int = 24):
    from datetime import datetime, timezone
    import shutil

    hls_base = Path(settings.media_dir, "hls")
    if not hls_base.exists():
        return

    now = datetime.now(timezone.utc).timestamp()
    for job_dir in hls_base.iterdir():
        if job_dir.is_dir():
            mtime = job_dir.stat().st_mtime
            if (now - mtime) > max_age_hours * 3600:
                shutil.rmtree(job_dir, ignore_errors=True)
                logger.info(f"Cleaned up old job: {job_dir.name}")
