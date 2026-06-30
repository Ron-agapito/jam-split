#!/usr/bin/env python3
"""CLI for Jam Split stem separation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.config import ALL_STEMS, PRESETS, STEM_LABELS
from app.separator import create_job, mix_stems


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Split audio into stems (drums, bass, vocals, guitar, piano, other) using Demucs",
    )
    parser.add_argument("input", type=Path, help="Input audio file (MP3, WAV, FLAC, etc.)")
    parser.add_argument(
        "-o", "--output", type=Path, default=None,
        help="Output directory (default: output/<job_id>/)",
    )
    parser.add_argument(
        "--exclude", nargs="+", choices=ALL_STEMS, metavar="STEM",
        help="Stems to remove when building a mix (e.g. --exclude vocals)",
    )
    parser.add_argument(
        "--preset", choices=PRESETS.keys(),
        help="Use a preset exclusion (karaoke, no_drums, acapella, etc.)",
    )
    parser.add_argument(
        "--stems-only", action="store_true",
        help="Only output individual stems, skip mix",
    )
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: file not found: {args.input}", file=sys.stderr)
        return 1

    print(f"Separating {args.input.name} with htdemucs_6s…")
    job = create_job(args.input, args.input.name)

    if job.status.value == "error":
        print(f"Error: {job.error}", file=sys.stderr)
        return 1

    out_dir = Path("output") / job.id
    if args.output:
        import shutil
        args.output.mkdir(parents=True, exist_ok=True)
        for stem in job.stems:
            shutil.copy2(out_dir / f"{stem}.wav", args.output / f"{stem}.wav")
        out_dir = args.output

    print(f"\nStems written to {out_dir}/")
    for stem in job.stems:
        print(f"  • {STEM_LABELS[stem]:8}  {stem}.wav")

    if args.stems_only:
        return 0

    exclude = list(args.exclude or ())
    if args.preset:
        exclude = list(PRESETS[args.preset]["exclude"])

    if exclude:
        mix_name = "mix"
        mix_path = mix_stems(job.id, exclude=exclude, output_name=mix_name)
        if args.output:
            import shutil
            shutil.copy2(mix_path, args.output / f"{mix_name}.wav")
        included = [s for s in ALL_STEMS if s not in exclude]
        print(f"\nMix (without {', '.join(exclude)}):")
        print(f"  → {mix_path}")
        print(f"  Includes: {', '.join(included)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
