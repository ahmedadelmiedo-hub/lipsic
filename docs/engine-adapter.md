# Animation engine adapter contract

Lipsic deliberately isolates the model runtime. This avoids coupling the API and job system to a single research model before Arabic speech quality has been measured.

## Required command contract

Set `LIPSIC_ENGINE_COMMAND` to an executable command (plus fixed arguments, if needed). Lipsic appends:

| Argument | Meaning |
|---|---|
| `--portrait` | Absolute path to the uploaded still portrait |
| `--audio` | Absolute path to the finished voice track |
| `--output` | Absolute path where the adapter must write an MP4 |
| `--width` | Target width (default 1280) |
| `--height` | Target height (default 720) |
| `--fps` | Target frame rate (default 25) |

The adapter must exit with code 0 and create a valid MP4 at `--output`. It should preserve the presenter's identity, animate mouth movement from the supplied audio, and ideally provide natural head motion and facial expressions.

## Model selection gate

Do not select a model based only on a demo. Test the actual Arabic Fish Audio voice track. Score:

1. Arabic phoneme-to-mouth alignment and timing.
2. Identity consistency across the whole clip.
3. Natural head movement and expression without face warping.
4. 720p output stability.
5. Render speed and peak VRAM.
6. Commercial-use license and redistribution restrictions.

Acceptance sequence: 30-second Arabic sample, then a 3–5 minute episode. Keep the same source portrait and voice sample when comparing candidate engines.

## Output behavior

The adapter may emit a silent video or a video with audio. Lipsic remuxes the supplied audio as the authoritative final track during assembly, so the final MP4 uses the exact uploaded voice file.

## Security

The command is parsed into arguments and launched without a shell. Do not embed shell pipelines, API keys, or user-controlled arguments in `LIPSIC_ENGINE_COMMAND`. Install and pin the model runtime separately; do not download arbitrary weights at job time.
