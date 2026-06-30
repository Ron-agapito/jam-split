# Jam Split

Split any song into individual stems — drums, bass, vocals, guitar, piano, and other instruments — using [Demucs](https://github.com/facebookresearch/demucs) (htdemucs_6s via ONNX).

Part of [Chordle](https://chordle.online/) — music games, ear training, and tools for musicians.

Upload an MP3, WAV, FLAC, or other audio file, download each stem, or build a custom mix with specific parts removed (karaoke, no drums, vocals only, etc.).

## Quick start

```bash
python3.11 -m venv .venv   # or python3 if 3.10–3.13
source .venv/bin/activate
pip install -r requirements.txt

# Web UI
uvicorn app.main:app --reload

# CLI
python -m app.cli song.mp3 --preset karaoke
python -m app.cli song.mp3 --exclude vocals guitar
python -m app.cli song.mp3 --stems-only
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) for the web interface.

## Stems

The **htdemucs_6s** model produces 6 stems:

| Stem | Description |
|------|-------------|
| drums | Kick, snare, cymbals, percussion |
| bass | Bass guitar, synth bass |
| vocals | Lead and backing vocals |
| guitar | Electric and acoustic guitar |
| piano | Piano and keys |
| other | Everything else (synths, strings, etc.) |

## Remove stems / presets

**Web UI:** Use quick presets or check stems to exclude, then click "Build custom mix".

**CLI presets:**

- `karaoke` / `instrumental` — remove vocals
- `no_drums` — remove drums
- `no_bass` — remove bass
- `no_guitar` — remove guitar
- `no_piano` — remove piano
- `acapella` — vocals only

```bash
python -m app.cli track.mp3 --preset no_guitar -o ./stems/
python -m app.cli track.mp3 --exclude vocals drums -o ./backing/
```

## Requirements

- Python 3.10–3.13 (use 3.11 if your default Python is newer — `onnxruntime` may not support bleeding-edge versions yet)
- ~200 MB model download on first run (cached by Hugging Face)
- CPU works out of the box; uses CoreML on Apple Silicon automatically

## API

| Endpoint | Description |
|----------|-------------|
| `POST /api/separate` | Upload audio, returns job with stems |
| `GET /api/jobs/{id}/download/{stem}` | Download a stem WAV |
| `POST /api/jobs/{id}/mix` | Build mix with `{"exclude": ["vocals"]}` |
| `POST /api/jobs/{id}/preset/{preset}` | Apply a named preset |

## License

Uses demucs-onnx and pre-trained Demucs models. See upstream licenses for model terms.
