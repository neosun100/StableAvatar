FROM nvidia/cuda:12.4.1-cudnn-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.10 python3-pip python3.10-venv git ffmpeg libsm6 libxext6 \
    libgl1-mesa-glx libglib2.0-0 wget curl && \
    ln -sf /usr/bin/python3.10 /usr/bin/python && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements first for caching
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch==2.6.0 torchvision==0.21.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124 && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir fastmcp flasgger flask-cors gunicorn audio-separator[gpu]

# Copy application code
COPY . .

# Create directories
RUN mkdir -p /tmp/stableavatar/uploads /tmp/stableavatar/outputs outputs

EXPOSE 8400

ENV PORT=8400
ENV GPU_IDLE_TIMEOUT=300
ENV GRADIO_SERVER_NAME=0.0.0.0

CMD ["python", "server.py"]
