from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Sequence

import numpy as np
import soundfile as sf
from demucs_onnx import separate, write_audio

from app.config import ALL_STEMS, MODEL, OUTPUT_DIR, UPLOAD_DIR


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETE = "complete"
    ERROR = "error"


@dataclass
class Job:
    id: str
    filename: str
    status: JobStatus = JobStatus.PENDING
    error: str | None = None
    sample_rate: int = 44100
    stems: list[str] = field(default_factory=list)


_jobs: dict[str, Job] = {}


def get_job(job_id: str) -> Job | None:
    return _jobs.get(job_id)


def job_output_dir(job_id: str) -> Path:
    return OUTPUT_DIR / job_id


def _run_separation(input_path: Path, job: Job) -> None:
    job.status = JobStatus.PROCESSING
    out_dir = job_output_dir(job.id)
    out_dir.mkdir(parents=True, exist_ok=True)

    info = sf.info(str(input_path))
    job.sample_rate = info.samplerate

    stems = separate(
        input_path,
        out_dir,
        model=MODEL,
        progress=False,
        verbose=False,
        output_format="wav",
    )
    job.stems = list(stems.keys())
    job.status = JobStatus.COMPLETE


def create_job(upload_path: Path, original_filename: str) -> Job:
    job_id = uuid.uuid4().hex[:12]
    job = Job(id=job_id, filename=original_filename)
    _jobs[job_id] = job

    dest = UPLOAD_DIR / f"{job_id}{upload_path.suffix}"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(upload_path.read_bytes())

    try:
        _run_separation(dest, job)
    except Exception as exc:
        job.status = JobStatus.ERROR
        job.error = str(exc)
    return job


def stem_path(job_id: str, stem: str) -> Path:
    return job_output_dir(job_id) / f"{stem}.wav"


def mix_stems(
    job_id: str,
    include: Sequence[str] | None = None,
    exclude: Sequence[str] | None = None,
    output_name: str = "mix",
) -> Path:
    job = _jobs[job_id]
    if job.status != JobStatus.COMPLETE:
        raise ValueError("Job is not complete")

    if include is not None:
        stems_to_mix = list(include)
    else:
        excluded = set(exclude or ())
        stems_to_mix = [s for s in ALL_STEMS if s not in excluded and stem_path(job_id, s).exists()]

    if not stems_to_mix:
        raise ValueError("No stems selected for mix")

    arrays = []
    for stem in stems_to_mix:
        path = stem_path(job_id, stem)
        if not path.exists():
            raise ValueError(f"Stem not found: {stem}")
        audio, _ = sf.read(str(path), always_2d=True)
        arrays.append(audio.T)

    mixed = np.sum(np.stack(arrays, axis=0), axis=0)
    out_path = job_output_dir(job_id) / f"{output_name}.wav"
    write_audio(out_path, mixed, job.sample_rate)
    return out_path
