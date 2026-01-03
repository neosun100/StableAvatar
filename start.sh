#!/bin/bash
set -e

echo "🚀 StableAvatar Docker Launcher"
echo "================================"

# Check nvidia-docker
if ! command -v nvidia-smi &> /dev/null; then
    echo "❌ nvidia-smi not found. Please install NVIDIA drivers."
    exit 1
fi

if ! docker info 2>/dev/null | grep -q "Runtimes.*nvidia"; then
    echo "❌ nvidia-docker runtime not found."
    exit 1
fi

echo "✅ NVIDIA Docker environment OK"

# Auto-select GPU with least memory usage
GPU_ID=$(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits | \
         sort -t',' -k2 -n | head -1 | cut -d',' -f1 | tr -d ' ')
export NVIDIA_VISIBLE_DEVICES=$GPU_ID

GPU_NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader -i $GPU_ID)
GPU_MEM=$(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader -i $GPU_ID)
echo "✅ Selected GPU $GPU_ID: $GPU_NAME ($GPU_MEM)"

# Load .env if exists
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Set defaults
export PORT=${PORT:-8400}
export GPU_IDLE_TIMEOUT=${GPU_IDLE_TIMEOUT:-300}
export GPU_MEMORY_MODE=${GPU_MEMORY_MODE:-model_cpu_offload}

# Check port availability
if ss -tlnp | grep -q ":$PORT "; then
    echo "❌ Port $PORT is already in use"
    exit 1
fi

# Check checkpoints
if [ ! -d "checkpoints/StableAvatar-1.3B" ]; then
    echo "⚠️  Checkpoints not found. Downloading..."
    pip install -q "huggingface_hub[cli]"
    mkdir -p checkpoints
    huggingface-cli download FrancisRing/StableAvatar --local-dir ./checkpoints
fi

echo ""
echo "🔧 Configuration:"
echo "   Port: $PORT"
echo "   GPU: $GPU_ID"
echo "   Memory Mode: $GPU_MEMORY_MODE"
echo ""

# Start docker-compose
docker compose up -d --build

echo ""
echo "✅ StableAvatar started successfully!"
echo ""
echo "📍 Access URLs:"
echo "   UI:      http://0.0.0.0:$PORT"
echo "   API:     http://0.0.0.0:$PORT/api"
echo "   Docs:    http://0.0.0.0:$PORT/docs"
echo "   Health:  http://0.0.0.0:$PORT/health"
echo ""
echo "📝 Logs: docker compose logs -f"
echo "🛑 Stop: docker compose down"
