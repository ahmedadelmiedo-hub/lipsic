# API usage

Base URL: `http://localhost:8000`

## Create a video job

```bash
curl -X POST http://localhost:8000/v1/jobs \
  -F "portrait=@presenter.png" \
  -F "audio=@episode.wav" \
  -F "script=النص المستخدم في الحلقة"
```

Response:

```json
{
  "job_id": "generated-id",
  "status": "queued",
  "status_url": "/v1/jobs/generated-id"
}
```

Poll `GET /v1/jobs/{job_id}`. When `status` is `completed`, download `GET /v1/jobs/{job_id}/result`.

If no animation adapter is configured, the job transitions to `failed` with an explicit configuration error. This is intentional: Lipsic never returns a fake or placeholder video as a successful render.

## Register a reusable character

```bash
curl -X POST http://localhost:8000/v1/characters \
  -F "name=Main Presenter" \
  -F "portrait=@presenter.png"
```

The first API iteration stores the portrait profile and exposes it through `GET /v1/characters`. A later iteration will let job creation reference a stored character ID rather than uploading the portrait each time.

## Status fields

- `queued`: accepted and waiting for processing
- `processing`: animation/assembly in progress
- `completed`: final MP4 exists and is downloadable
- `failed`: processing stopped; inspect the `error` field

Stages: `queued`, `animation`, `assembly`, `completed`, `failed`.
