# Animation model evaluation

Status: **candidate evaluation — no backend selected as production-ready yet**.

The target is one stable presenter image, Arabic Fish Audio narration, visible mouth movement, subtle head/expression motion, and 3–5 minute episodes at 720p.

## Candidate A: Hallo2 — first long-form candidate

Official repository: https://github.com/fudan-generative-vision/hallo2

Hallo2 is explicitly designed for long-duration, high-resolution audio-driven portrait animation and its repository identifies an MIT license. That makes it the first candidate to test against the 3–5 minute requirement.

Risks to validate:
- Arabic speech was not confirmed as an officially supported language in the project materials reviewed.
- Long-duration architecture does not guarantee fast rendering or stable identity on free/low-memory GPUs.
- The user's illustrated portrait may need careful preprocessing to become a compatible face reference.

## Candidate B: EchoMimic V2 — motion-rich alternative

Official repository: https://github.com/antgroup/echomimic_v2

EchoMimic V2 targets audio-driven semi-body human animation and its repository identifies an Apache-2.0 license. It is worth testing if natural head and upper-body motion is more important than the simplest portrait-only pipeline.

Risks to validate:
- The repository's demonstrated speech examples do not establish Arabic quality.
- Its semi-body generation may increase GPU cost and complexity relative to a face-focused presenter.
- The 3–5 minute episode workflow must be benchmarked; short demos are not evidence of long-form stability.

## Decision rule

Do not hard-code either model as the production engine until both are tested with the exact same:
- 30-second Arabic Fish Audio sample
- Presenter reference image supplied for Lipsic
- 720p target
- Same evaluation checklist

Score each from 1–5 for Arabic lip-sync, identity consistency, head/expression naturalness, render time, peak VRAM, and operational stability. Record the model/code license separately from the license and usage terms of downloaded weights.

## Acceptance gates

1. 30-second Arabic clip: mouth timing must be visibly aligned and the face must remain recognizable.
2. 3–5 minute clip: no major identity drift, frozen sections, or audio/video duration mismatch.
3. Final MP4: 1280x720, 25 fps, H.264/AAC, exact supplied Fish Audio track.
4. Deployment: reproducible install, pinned dependencies, model checksums, and clear GPU memory requirements.

Until these gates pass, the API remains engine-neutral and will report a clear job failure if no adapter is configured. This is preferable to silently producing a fake success.
