"""
StableAvatar MCP Server - Model Context Protocol interface
"""
import os
import sys
import shutil
import tempfile
from typing import Optional
from fastmcp import FastMCP

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gpu_manager import gpu_manager
from core import load_pipeline, generate_video

mcp = FastMCP("StableAvatar")

@mcp.tool()
def generate_avatar_video(
    image_path: str,
    audio_path: str,
    output_path: Optional[str] = None,
    prompt: str = "",
    negative_prompt: str = "",
    width: int = 512,
    height: int = 512,
    num_inference_steps: int = 50,
    seed: int = -1,
    text_guide_scale: float = 3.0,
    audio_guide_scale: float = 5.0,
    guidance_scale: float = 6.0,
    fps: int = 25,
    clip_sample_n_frames: int = 81,
    overlap_window_length: int = 5,
    teacache_threshold: float = 0.0,
    num_skip_start_steps: int = 5
) -> dict:
    """
    Generate audio-driven avatar video from a reference image and audio file.
    
    Args:
        image_path: Path to the reference image (PNG/JPG)
        audio_path: Path to the driving audio file (WAV/MP3)
        output_path: Optional output video path. If not provided, saves to /tmp/stableavatar/outputs/
        prompt: Text prompt describing the scene/action
        negative_prompt: Negative prompt for unwanted elements
        width: Output video width (256-2048, default 512)
        height: Output video height (256-2048, default 512)
        num_inference_steps: Number of denoising steps (10-100, default 50)
        seed: Random seed (-1 for random)
        text_guide_scale: Text guidance scale (1.0-10.0, default 3.0)
        audio_guide_scale: Audio guidance scale (1.0-10.0, default 5.0)
        guidance_scale: Overall guidance scale (1.0-10.0, default 6.0)
        fps: Output video FPS (default 25)
        clip_sample_n_frames: Frames per clip (41-321, must be 4n+1, default 81)
        overlap_window_length: Overlap between clips (1-20, default 5)
        teacache_threshold: TeaCache acceleration threshold (0 to disable, 0.1 recommended)
        num_skip_start_steps: Steps to skip for TeaCache (default 5)
    
    Returns:
        dict with status, video_path, seed, and any error message
    """
    try:
        # Validate inputs
        if not os.path.exists(image_path):
            return {'status': 'error', 'error': f'Image not found: {image_path}'}
        if not os.path.exists(audio_path):
            return {'status': 'error', 'error': f'Audio not found: {audio_path}'}
        
        # Set output directory
        output_dir = os.path.dirname(output_path) if output_path else '/tmp/stableavatar/outputs'
        os.makedirs(output_dir, exist_ok=True)
        
        # Load pipeline
        pipeline = gpu_manager.get_pipeline(load_pipeline)
        
        # Generate video
        video_path, actual_seed = generate_video(
            pipeline=pipeline,
            image_path=image_path,
            audio_path=audio_path,
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            num_inference_steps=num_inference_steps,
            seed=seed,
            text_guide_scale=text_guide_scale,
            audio_guide_scale=audio_guide_scale,
            guidance_scale=guidance_scale,
            fps=fps,
            clip_sample_n_frames=clip_sample_n_frames,
            overlap_window_length=overlap_window_length,
            teacache_threshold=teacache_threshold,
            num_skip_start_steps=num_skip_start_steps,
            output_dir=output_dir
        )
        
        # Move to specified output path if provided
        if output_path and video_path != output_path:
            shutil.move(video_path, output_path)
            video_path = output_path
        
        return {
            'status': 'success',
            'video_path': video_path,
            'seed': actual_seed,
            'parameters': {
                'width': width,
                'height': height,
                'steps': num_inference_steps,
                'fps': fps
            }
        }
    except Exception as e:
        return {'status': 'error', 'error': str(e)}

@mcp.tool()
def get_gpu_status() -> dict:
    """
    Get current GPU status including memory usage and model state.
    
    Returns:
        dict with GPU information:
        - model_loaded: Whether the model is currently loaded
        - loading: Whether the model is currently being loaded
        - gpu.device: GPU device name
        - gpu.memory_allocated: Currently allocated GPU memory
        - gpu.memory_reserved: Reserved GPU memory
        - gpu.memory_total: Total GPU memory
    """
    return gpu_manager.get_status()

@mcp.tool()
def release_gpu_memory() -> dict:
    """
    Release GPU memory by unloading the model.
    Use this when you need to free up VRAM for other tasks.
    
    Returns:
        dict with status of the operation
    """
    try:
        gpu_manager.force_offload()
        return {'status': 'success', 'message': 'GPU memory released successfully'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}

@mcp.tool()
def extract_audio_from_video(video_path: str, output_path: Optional[str] = None) -> dict:
    """
    Extract audio from a video file.
    
    Args:
        video_path: Path to the input video file
        output_path: Optional output audio path. If not provided, saves next to video with .wav extension
    
    Returns:
        dict with status and audio_path
    """
    import subprocess
    try:
        if not os.path.exists(video_path):
            return {'status': 'error', 'error': f'Video not found: {video_path}'}
        
        if output_path is None:
            output_path = os.path.splitext(video_path)[0] + '.wav'
        
        subprocess.run([
            'ffmpeg', '-y', '-i', video_path, '-vn', '-acodec', 'pcm_s16le',
            '-ar', '16000', '-ac', '1', output_path
        ], check=True, capture_output=True)
        
        return {'status': 'success', 'audio_path': output_path}
    except subprocess.CalledProcessError as e:
        return {'status': 'error', 'error': f'FFmpeg error: {e.stderr.decode()}'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}

@mcp.tool()
def separate_vocals(audio_path: str, output_path: Optional[str] = None) -> dict:
    """
    Separate vocals from background music in an audio file.
    Useful for cleaner lip synchronization.
    
    Args:
        audio_path: Path to the input audio file
        output_path: Optional output path for vocals. If not provided, saves with _vocals suffix
    
    Returns:
        dict with status and vocals_path
    """
    try:
        if not os.path.exists(audio_path):
            return {'status': 'error', 'error': f'Audio not found: {audio_path}'}
        
        from audio_separator.separator import Separator
        
        model_path = 'checkpoints/Kim_Vocal_2.onnx'
        if not os.path.exists(model_path):
            return {'status': 'error', 'error': 'Vocal separation model not found'}
        
        output_dir = tempfile.mkdtemp()
        separator = Separator(
            output_dir=output_dir,
            output_single_stem='vocals',
            model_file_dir=os.path.dirname(model_path)
        )
        separator.load_model(os.path.basename(model_path))
        outputs = separator.separate(audio_path)
        
        vocals_file = os.path.join(output_dir, outputs[0])
        
        if output_path is None:
            base, ext = os.path.splitext(audio_path)
            output_path = f"{base}_vocals{ext}"
        
        shutil.move(vocals_file, output_path)
        shutil.rmtree(output_dir, ignore_errors=True)
        
        return {'status': 'success', 'vocals_path': output_path}
    except ImportError:
        return {'status': 'error', 'error': 'audio-separator not installed'}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}

if __name__ == "__main__":
    mcp.run()
