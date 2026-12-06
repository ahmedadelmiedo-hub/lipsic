# Lipsic — Instinct Human Presenter Engine

Lipsic is a self-hostable, API-first talking-presenter pipeline for turning a still character portrait + a finished voice track into a 720p MP4. The initial target is Arabic narration, Fish Audio voice files, one reusable presenter identity, and a fixed studio background.

## Current implementation status

This repository contains the API, persistent job state, upload handling, worker pipeline, FFmpeg assembly, and an external animation-engine adapter contract.

**Important:** the animation backend is an integration point, not a bundled pretrained model. No model weights are included. A real Arabic acceptance test must pass before calling the video-generation path production-ready. The API reports a clear error if the animation command is not configured.

## Architecture

```
Instinct / client
      |
      v
 FastAPI  ---- SQLite job registry
      |
      v
 Background worker
      |
      +--> portrait + Fish Audio file
      |
      +--> configured animation engine (external command adapter)
      |
      +--> FFmpeg: compose animated presenter + studio background/audio
      |
      v
 MP4 result + job status
```

## Quick start (local CPU API; animation requires a compatible GPU backend)

1. Install Python 3.11+ and FFmpeg.
2. Create an environment and install dependencies:

   ```bash
   python -m venv .venv
   # Windows: .venv\\Scripts\\activate
   # Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Start the API:

   ```bash
   uvicorn lipsic.main:app --host 0.0.0.0 --port 8000
   ```

4. Open `http://localhost:8000/docs`.

## Configure an animation backend

Set `LIPSIC_ENGINE_COMMAND` to a command-line adapter that accepts the arguments documented in [docs/engine-adapter.md](docs/engine-adapter.md). The adapter must generate a silent or audio-bearing presenter video from a portrait and WAV audio. Lipsic validates the output and performs final muxing.

The command is executed without a shell. Do not put secrets in the command string. Use environment variables for credentials.

## API

- `GET /health` — service health
- `POST /v1/jobs` — create a job (multipart: `portrait`, `audio`, optional `script`)
- `GET /v1/jobs/{job_id}` — status and progress
- `GET /v1/jobs/{job_id}/result` — download completed MP4
- `GET /v1/characters` — list registered character profiles
- `POST /v1/characters` — register a reusable portrait profile

See [docs/api.md](docs/api.md).

## Defaults

- Output: 1280x720, 25 fps, H.264/AAC, MP4
- Background: configured fixed studio image (optional; otherwise engine output background is retained)
- Audio: uploaded finished voice track (Fish Audio output supported as a normal audio file)
- Job state: SQLite locally; use a managed database/object store for multi-instance deployment
- Worker: in-process background task for the first version; use a queue-backed worker for production

## Security and deployment notes

- Keep the API private behind authentication before exposing it to agents or the public internet.
- Store uploaded files outside the web root.
- Set upload size limits and retention policies in production.
- Do not commit voice files, portraits, model weights, API keys, or generated videos.
- GPU hosting is provider-dependent; free GPU quotas are not guaranteed or unlimited.

## Roadmap

1. Validate one Arabic 30-second sample with a selected backend.
2. Measure lip-sync quality, identity consistency, render time, and VRAM.
3. Validate a full 3–5 minute episode.
4. Move jobs to a durable queue and assets to object storage.
5. Add authentication, per-agent tokens, retries, and observability.
