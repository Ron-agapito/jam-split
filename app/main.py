from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import ALL_STEMS, PRESETS, STATIC_DIR, STEM_LABELS
from app.separator import (
    JobStatus,
    create_job,
    get_job,
    job_output_dir,
    mix_stems,
    stem_path,
)

app = FastAPI(title="Jam Split", description="AI stem separation with Demucs")

ALLOWED_EXTENSIONS = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".wma"}


class MixRequest(BaseModel):
    exclude: list[str] = Field(default_factory=list)
    include: list[str] | None = None
    output_name: str = "mix"


@app.get("/api/health")
def health():
    return {"status": "ok", "model": "htdemucs_6s", "stems": list(ALL_STEMS)}


@app.get("/api/presets")
def presets():
    return {
        key: {"label": val["label"], "exclude": list(val["exclude"])}
        for key, val in PRESETS.items()
    }


@app.get("/api/stems")
def stems():
    return {
        "stems": [
            {"id": s, "label": STEM_LABELS[s]} for s in ALL_STEMS
        ]
    }


@app.post("/api/separate")
async def separate_audio(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(400, "No filename provided")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            400,
            f"Unsupported format '{ext}'. Use: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    content = await file.read()
    if not content:
        raise HTTPException(400, "Empty file")

    tmp = Path("/tmp") / f"jam-split-upload{ext}"
    tmp.write_bytes(content)

    loop = asyncio.get_event_loop()
    try:
        job = await loop.run_in_executor(None, create_job, tmp, file.filename)
    except Exception as exc:
        raise HTTPException(500, f"Separation failed: {exc}") from exc
    finally:
        tmp.unlink(missing_ok=True)

    if job.status == JobStatus.ERROR:
        raise HTTPException(500, job.error or "Separation failed")

    return {
        "job_id": job.id,
        "filename": job.filename,
        "status": job.status.value,
        "stems": job.stems,
        "sample_rate": job.sample_rate,
    }


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return {
        "job_id": job.id,
        "filename": job.filename,
        "status": job.status.value,
        "stems": job.stems,
        "error": job.error,
    }


@app.get("/api/jobs/{job_id}/download/{stem}")
def download_stem(job_id: str, stem: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job.status != JobStatus.COMPLETE:
        raise HTTPException(400, "Job not complete")

    if stem == "mix" or stem.startswith("mix-"):
        path = job_output_dir(job_id) / f"{stem}.wav"
    else:
        if stem not in ALL_STEMS:
            raise HTTPException(400, f"Unknown stem: {stem}")
        path = stem_path(job_id, stem)

    if not path.exists():
        raise HTTPException(404, f"File not found: {stem}")

    return FileResponse(path, filename=f"{Path(job.filename).stem}_{stem}.wav")


@app.post("/api/jobs/{job_id}/mix")
def create_mix(job_id: str, body: MixRequest):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job.status != JobStatus.COMPLETE:
        raise HTTPException(400, "Job not complete")

    invalid = set(body.exclude) - set(ALL_STEMS)
    if invalid:
        raise HTTPException(400, f"Unknown stems: {sorted(invalid)}")

    try:
        out = mix_stems(
            job_id,
            include=body.include,
            exclude=body.exclude,
            output_name=body.output_name,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

    included = body.include or [s for s in ALL_STEMS if s not in body.exclude]
    return {
        "output": out.name,
        "included_stems": included,
        "download_url": f"/api/jobs/{job_id}/download/{body.output_name}",
    }


@app.post("/api/jobs/{job_id}/preset/{preset_id}")
def apply_preset(job_id: str, preset_id: str):
    if preset_id not in PRESETS:
        raise HTTPException(404, f"Unknown preset: {preset_id}")

    preset = PRESETS[preset_id]
    output_name = f"mix-no-{'-'.join(preset['exclude'])}" if len(preset["exclude"]) == 1 else f"mix-{preset_id}"

    return create_mix(
        job_id,
        MixRequest(exclude=list(preset["exclude"]), output_name=output_name),
    )


app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
