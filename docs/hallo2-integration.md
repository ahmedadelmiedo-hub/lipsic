# Hallo2 backend integration

Lipsic now has a native adapter for the official
[fudan-generative-vision/hallo2](https://github.com/fudan-generative-vision/hallo2)
long-duration inference script. The adapter:
- converts uploaded Fish Audio media to mono 16 kHz WAV with FFmpeg;
- writes a per-job inference YAML without changing the checked-in model config;
- invokes `scripts/inference_long.py` in the isolated Hallo2 Python environment;
- expects the official merged MP4 and passes it into Lipsic's final 720p/AAC assembly.

## Install the model runtime separately

Hallo2's official README specifies Ubuntu 20.04/22.04, CUDA 11.8, Python 3.10,
PyTorch 2.2.2 / torchvision 0.17.2 / torchaudio 2.2.2, FFmpeg, and an A100 as
the tested GPU. It requires the pretrained model tree described in that README.
Do not install Hallo2's research dependencies into the lightweight Lipsic API
environment; keep the two Python environments isolated.

Official installation and weight layout:
https://github.com/fudan-generative-vision/hallo2#installation

## Lipsic environment

Set:
- `LIPSIC_ENGINE_BACKEND=hallo2`
- `LIPSIC_HALLO2_ROOT=/absolute/path/to/hallo2`
- `LIPSIC_HALLO2_PYTHON=/absolute/path/to/hallo2-python`
- optionally `LIPSIC_HALLO2_CONFIG=configs/inference/long.yaml`
- optionally `LIPSIC_HALLO2_TIMEOUT_SECONDS=21600`

The root must contain `scripts/inference_long.py`, the config file, and all
pretrained weights referenced by the config. The API/worker process must be
able to read that directory and access the same CUDA device.

## Important acceptance limitations

This is a real invocation adapter, not a claim that the model has already run
inside this repository. Model weights are not committed, and no GPU render has
been executed by this change.

The upstream configuration uses Wav2Vec2 Base 960h, an English-trained speech
encoder. Arabic lip-sync is therefore **unverified and a material risk**; a
30-second Arabic Fish Audio test is mandatory before using it for episodes.
The illustrated presenter image must also pass upstream face analysis and
preprocessing, which rely on face-region detection. This must be tested against
the actual portrait rather than assumed.

The upstream model produces a full-frame video, not an alpha-matted presenter.
Consequently, Lipsic cannot yet place the animated figure cleanly over the
separate fixed studio background. That requires a tested foreground-matting
stage or model output with transparency. The current adapter does not fake
that capability.

## Output

The long inference script produces `merge_video.mp4` under the job's private
working directory. Lipsic then re-muxes the original uploaded audio and
normalizes the final file to the configured 1280x720, 25 fps H.264/AAC output.
