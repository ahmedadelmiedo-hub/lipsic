# GPU runtime plan for Lipsic

## Decision

Use an ephemeral H100 GPU worker for the first TA2.0 evaluation, not a permanent always-on server. TA2.0's public release reports a 14.5 GB checkpoint and documents successful verification on an NVIDIA H100. Its published inference profile is 480x832 at 25 fps. It does not document Arabic support, so the first run is an experiment, not a production promise.

Official model sources:
- Runtime: https://github.com/neosapience/TA2.0
- Weights: https://huggingface.co/neosapience/TA2.0
- Model card: https://github.com/neosapience/TA2.0/blob/main/MODEL_CARD.md

## Hosting options checked (6 Dec 2026)

| Option | Published detail | Suitability |
|---|---|---|
| Hugging Face ZeroGPU | Free tier lists 5 GPU minutes/day; ZeroGPU hosting is Gradio-only | Tiny smoke test only, not a dependable 3–5 minute production worker |
| Kaggle Notebooks | Free P100 can be requested; availability may queue | Notebook experiment only; not a persistent API worker |
| RunPod H100 | Public pricing page lists H100 hourly options; price varies by cloud/region | Practical short-lived worker for the first real benchmark |
| Hugging Face paid GPU Spaces | Paid GPU Spaces are billed while running | Possible, but persistent service costs continue while the Space runs |

Pricing is volatile and must be checked at launch. Do not leave a paid GPU instance running between jobs.

## First-run sequence

1. Provision one temporary H100 worker in a supported Linux/CUDA environment.
2. Clone the official TA2.0 repository and install its pinned requirements in the documented CUDA-enabled PyTorch container. Do not replace the container's CUDA PyTorch with a CPU wheel.
3. Download model assets through the official Hugging Face model loader; verify the published release manifest/checkpoint hashes.
4. Run the official one-step smoke test, then a 15–30 second Arabic Fish Audio sample using the user's supplied illustrated portrait.
5. Record actual GPU model, peak VRAM, startup/download time, render time, output duration, and visual/audio quality.
6. Stop the GPU worker immediately after the test and preserve only logs and the resulting sample.
7. If Arabic lip timing and the illustrated portrait pass, add a TA2.0 adapter to Lipsic and repeat with a 3–5 minute input. If either fails, stop rather than scaling compute.

## Why not use the current free tiers as the production backend?

- Hugging Face ZeroGPU is quota-limited on free accounts and requires the Gradio SDK for hosted ZeroGPU Spaces; this does not directly host Lipsic's existing FastAPI worker unchanged.
- Kaggle's free GPU is a notebook accelerator with queue/availability limits, not a durable always-on inference API.
- GitHub Actions runners are not a substitute for a CUDA GPU worker.

## Unresolved external dependency

This workspace has GitHub access but no connected GPU provider account, no cloud project credentials, and no GPU runtime. It cannot create or pay for a third-party compute instance on the user's behalf. The remaining external prerequisite is an authorized GPU-provider account/project with permission to launch a temporary H100 worker. Never put provider credentials or Hugging Face tokens in the repository; pass them as runtime secrets.

## Production architecture after validation

Keep the API/control plane separate from GPU inference:
- Lipsic FastAPI stores jobs and exposes status/results.
- A durable queue dispatches render jobs.
- An ephemeral GPU worker downloads the character/audio inputs, runs the selected model, uploads the MP4, and shuts down.
- Object storage holds private inputs and outputs; the API returns authenticated download links.
- Worker lease/heartbeat and retry state make interrupted jobs resumable.

Do not implement a permanent GPU process until the Arabic sample passes. The model and image/audio compatibility are the higher-risk unknowns, not the API plumbing.
