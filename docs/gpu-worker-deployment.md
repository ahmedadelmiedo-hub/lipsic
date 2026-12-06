# Lipsic GPU worker deployment

Lipsic now has a split deployment design: the existing API/control plane remains lightweight, while TA2.0 runs in a dedicated NVIDIA CUDA worker. The worker exposes an authenticated internal render endpoint and keeps Hugging Face model assets in a persistent cache volume.

## Important distinction

Committing this deployment package does **not** provision a GPU host or make the service public. It is the project-side deployment implementation. A machine or cloud deployment with an NVIDIA GPU, NVIDIA Container Toolkit, and permission to run the NVIDIA PyTorch 26.03 container is still required. The model weights are downloaded on first inference and are not stored in Git.

## GPU worker

- Image: upstream-compatible NVIDIA PyTorch 26.03 container.
- Model: official Neosapience TA2.0 source, cloned during image build.
- Model assets: downloaded by TA2.0 into the persistent Hugging Face cache volume.
- API: `GET /health`, authenticated `POST /v1/render`.
- Input: portrait image + Fish Audio file + optional prompt.
- Output: generated MP4.
- Security: worker token is mandatory; worker port is bound to loopback in the sample Compose file. Put it on a private network or behind authenticated TLS when deployed remotely.

## Connect Lipsic API

Set these environment variables on the Lipsic API service:

```env
LIPSIC_ENGINE_BACKEND=ta2_remote
LIPSIC_GPU_WORKER_URL=http://lipsic-gpu-worker:8100
LIPSIC_GPU_WORKER_TOKEN=replace-with-a-long-random-secret
LIPSIC_GPU_WORKER_TIMEOUT_SECONDS=21600
```

The API sends each queued job to the worker and stores the returned MP4 in the normal job directory. The existing FFmpeg assembly stage then normalizes the final output and restores the exact supplied audio track.

## Deploy

For a single Docker host running both the lightweight API and GPU worker, configure the worker token and remote worker settings in `.env`, then start the base API and GPU profile together using Docker Compose. The API reaches the worker over the Compose private network; the worker's host port is loopback-bound.

1. Use an NVIDIA GPU host with Docker, NVIDIA Container Toolkit, and sufficient VRAM. The upstream project reports about 13 GB CUDA allocation after model load and verified default inference on H100; use an H100/A100-class GPU for the first deployment benchmark.
2. Build and start the GPU worker using the Compose GPU profile on that host.
3. Set the same worker URL and token on the Lipsic API, using private networking. Do not expose port 8100 publicly.
4. Check the worker health endpoint; it must report `cuda: true` and a GPU name.
5. Submit a 15–30 second Arabic sample first. Do not treat Arabic lip synchronization as validated until the actual output passes review.
6. After the short sample passes, benchmark a 3–5 minute episode and measure peak VRAM, render time, and output integrity.

## Cost and lifecycle

For low-cost use, run the GPU worker only while jobs are being rendered, preserve its model cache on persistent storage, and stop the GPU host between batches. A free notebook session is not a reliable always-on production host.

## Known model limitations

TA2.0's published inference profile is 480x832 at 25 fps. Arabic support and the user's specific illustrated portrait style remain unverified. The existing Lipsic post-processing may upscale to 720p, but upscaling does not create additional model detail or prove lip-sync quality.
