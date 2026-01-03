# StableAvatar MCP Guide

## Overview

StableAvatar provides MCP (Model Context Protocol) tools for programmatic access to audio-driven avatar video generation.

## Available Tools

### 1. `generate_avatar_video`

Generate audio-driven avatar video from a reference image and audio file.

**Parameters:**
| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| image_path | string | ✅ | - | Path to reference image (PNG/JPG) |
| audio_path | string | ✅ | - | Path to driving audio (WAV/MP3) |
| output_path | string | ❌ | auto | Output video path |
| prompt | string | ❌ | "" | Text prompt describing scene |
| width | int | ❌ | 512 | Output width (256-2048) |
| height | int | ❌ | 512 | Output height (256-2048) |
| num_inference_steps | int | ❌ | 50 | Denoising steps (10-100) |
| seed | int | ❌ | -1 | Random seed (-1 for random) |
| text_guide_scale | float | ❌ | 3.0 | Text guidance (1.0-10.0) |
| audio_guide_scale | float | ❌ | 5.0 | Audio guidance (1.0-10.0) |
| fps | int | ❌ | 25 | Output FPS |
| clip_sample_n_frames | int | ❌ | 81 | Frames per clip (4n+1) |
| overlap_window_length | int | ❌ | 5 | Overlap between clips |
| teacache_threshold | float | ❌ | 0 | TeaCache acceleration (0.1 recommended) |

**Example:**
```python
result = await mcp_client.call_tool(
    "generate_avatar_video",
    {
        "image_path": "/path/to/reference.png",
        "audio_path": "/path/to/audio.wav",
        "prompt": "A person speaking naturally",
        "width": 512,
        "height": 512,
        "num_inference_steps": 50
    }
)
# Returns: {"status": "success", "video_path": "/path/to/output.mp4", "seed": 12345}
```

### 2. `get_gpu_status`

Get current GPU status including memory usage and model state.

**Example:**
```python
status = await mcp_client.call_tool("get_gpu_status", {})
# Returns: {
#   "model_loaded": true,
#   "loading": false,
#   "gpu": {
#     "device": "NVIDIA L40S",
#     "memory_allocated": "12.5 GB",
#     "memory_total": "45.0 GB"
#   }
# }
```

### 3. `release_gpu_memory`

Release GPU memory by unloading the model.

**Example:**
```python
result = await mcp_client.call_tool("release_gpu_memory", {})
# Returns: {"status": "success", "message": "GPU memory released successfully"}
```

### 4. `extract_audio_from_video`

Extract audio from a video file.

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| video_path | string | ✅ | Input video path |
| output_path | string | ❌ | Output audio path |

**Example:**
```python
result = await mcp_client.call_tool(
    "extract_audio_from_video",
    {"video_path": "/path/to/video.mp4"}
)
# Returns: {"status": "success", "audio_path": "/path/to/video.wav"}
```

### 5. `separate_vocals`

Separate vocals from background music for cleaner lip sync.

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| audio_path | string | ✅ | Input audio path |
| output_path | string | ❌ | Output vocals path |

**Example:**
```python
result = await mcp_client.call_tool(
    "separate_vocals",
    {"audio_path": "/path/to/audio.wav"}
)
# Returns: {"status": "success", "vocals_path": "/path/to/audio_vocals.wav"}
```

## MCP Configuration

Add to your MCP client configuration:

```json
{
  "mcpServers": {
    "stableavatar": {
      "command": "python",
      "args": ["/path/to/StableAvatar/mcp_server.py"],
      "env": {
        "GPU_IDLE_TIMEOUT": "300",
        "GPU_MEMORY_MODE": "model_cpu_offload"
      }
    }
  }
}
```

## Differences from REST API

| Feature | MCP | REST API |
|---------|-----|----------|
| File handling | Direct paths | Upload required |
| Async | Synchronous | Async with polling |
| Best for | Local automation | Web integration |
| GPU management | Shared | Shared |

## Tips

1. **Memory Management**: Call `release_gpu_memory` when done to free VRAM
2. **Vocal Separation**: Use `separate_vocals` for audio with background music
3. **TeaCache**: Set `teacache_threshold=0.1` for 3x faster generation
4. **Resolution**: Use 512x512 for fastest results, 832x480 for landscape
