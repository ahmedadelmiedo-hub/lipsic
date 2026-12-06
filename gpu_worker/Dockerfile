# Build on the NVIDIA PyTorch CUDA image used by the upstream TA2.0 verification.
FROM nvcr.io/nvidia/pytorch:26.03-py3

RUN apt-get update && apt-get install -y --no-install-recommends git ffmpeg && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir uv

WORKDIR /opt
RUN git clone --depth 1 https://github.com/neosapience/TA2.0.git /opt/TA2.0
RUN uv venv --system-site-packages /opt/TA2.0/.venv \
    && uv pip install --python /opt/TA2.0/.venv/bin/python --no-deps -r /opt/TA2.0/requirements.lock

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY app.py .
ENV TA2_ROOT=/opt/TA2.0
ENV TA2_PYTHON=/opt/TA2.0/.venv/bin/python
EXPOSE 8100
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8100"]
