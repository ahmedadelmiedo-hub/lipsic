# Animation model evaluation

Status: **no production-ready backend yet**. The target is a stable reusable illustrated presenter, Arabic Fish Audio narration, lip synchronization, subtle head/expression motion, and 3–5 minute episodes. Final delivery target: 1280×720, 25 fps.

## Candidate A: Hallo2 — long-form candidate, Arabic blocker

Official repository: https://github.com/fudan-generative-vision/hallo2

Hallo2 is explicitly designed for long-duration portrait animation. Its official inference README says the driving audio must be English and its configuration uses Wav2Vec2 Base 960h. Therefore it is **not an evidence-backed Arabic solution**. Do not spend GPU time treating Arabic support as established.

Other risks:
- The illustrated reference must pass upstream face detection and preprocessing.
- Output is a full-frame video, not a transparent presenter layer; a fixed studio background requires a separate validated compositing/matting stage.
- The long-form workflow still needs a real 3–5 minute stability and VRAM benchmark.

## Candidate B: EchoMimic V2 — motion-rich alternative, Arabic blocker

Official repository: https://github.com/antgroup/echomimic_v2

EchoMimic V2 targets semi-body audio-driven animation. Its published model release identifies training on English and Mandarin Chinese; its inference config references Wav2Vec2 Base 960h. Arabic quality is therefore unverified. Its pose-sequence input and GPU requirements also make it a heavier integration, not a drop-in solution for a single portrait plus audio.

## Candidate C: Neosapience TalkingAvatar (TA2.0) — illustration-style candidate, Arabic blocker

Official repository: https://github.com/neosapience/TA2.0  
Model card: https://huggingface.co/neosapience/TA2.0

TA2.0 generates expressive avatar video from one reference image and speech audio, and its training dataset contains anime-style characters, making its image domain potentially closer to an illustrated presenter. However:
- The released runtime uses `facebook/wav2vec2-base-960h`.
- Its published training dataset lists nine languages but does not include Arabic.
- Its published verification was performed on an NVIDIA H100; model weights are about 14.5 GB.
- The public verification demonstrates a short smoke test and default generation, not a 3–5 minute Arabic episode.

It is a sensible **short-sample research candidate** for stylized images, but not an established Arabic solution.

## Decision

None of these three candidates is currently verified for the actual combination of **Arabic audio + the user's illustrated portrait + long-form output**. Hallo2 remains the long-duration reference, while TA2.0 is the better image-domain candidate to test on a short clip. Neither should be labelled production-ready until tested with the actual Arabic input.

## Acceptance gates

1. 15–30 second Arabic Fish Audio sample: mouth timing visibly aligned; character identity preserved.
2. The exact illustrated reference passes preprocessing without replacing it with a generated lookalike.
3. 3–5 minute test: no major identity drift, frozen sections, or audio/video duration mismatch.
4. Final MP4: 1280×720, 25 fps, H.264/AAC, original supplied Fish Audio track.
5. Record peak VRAM, render time, dependency versions, checkpoint hashes, and license terms for both code and weights.

No GPU execution environment or model weights are connected to this workspace, so a rendered sample cannot be truthfully claimed yet. The current Hallo2 adapter is an integration only; it has not passed runtime validation.
