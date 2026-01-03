"""
StableAvatar Core - Shared inference logic
"""
import os
import torch
import datetime
import random
import numpy as np
import librosa
import subprocess
from diffusers import FlowMatchEulerDiscreteScheduler
from diffusers.utils import load_image
from transformers import AutoTokenizer, Wav2Vec2Model, Wav2Vec2Processor
from omegaconf import OmegaConf

from wan.models.wan_fantasy_transformer3d_1B import WanTransformer3DFantasyModel
from wan.models.wan_text_encoder import WanT5EncoderModel
from wan.models.wan_vae import AutoencoderKLWan
from wan.models.wan_image_encoder import CLIPModel
from wan.pipeline.wan_inference_long_pipeline import WanI2VTalkingInferenceLongPipeline
from wan.utils.fp8_optimization import replace_parameters_by_name, convert_weight_dtype_wrapper, convert_model_weight_to_float8
from wan.utils.utils import get_image_to_video_latent, save_videos_grid
from wan.models.cache_utils import get_teacache_coefficients

# Device setup
if torch.cuda.is_available():
    DEVICE = "cuda"
    DTYPE = torch.bfloat16 if torch.cuda.get_device_capability()[0] >= 8 else torch.float16
else:
    DEVICE = "cpu"
    DTYPE = torch.float32

MODEL_PATH = "checkpoints"
CONFIG_PATH = "deepspeed_config/wan2.1/wan_civitai.yaml"

def filter_kwargs(cls, kwargs):
    import inspect
    sig = inspect.signature(cls.__init__)
    valid_params = set(sig.parameters.keys()) - {'self', 'cls'}
    return {k: v for k, v in kwargs.items() if k in valid_params}

def load_pipeline():
    """Load the StableAvatar pipeline"""
    config = OmegaConf.load(CONFIG_PATH)
    pretrained_path = f"{MODEL_PATH}/Wan2.1-Fun-V1.1-1.3B-InP"
    wav2vec_path = f"{MODEL_PATH}/wav2vec2-base-960h"
    transformer_path = f"{MODEL_PATH}/StableAvatar-1.3B/transformer3d-square.pt"
    
    tokenizer = AutoTokenizer.from_pretrained(
        os.path.join(pretrained_path, config['text_encoder_kwargs'].get('tokenizer_subpath', 'tokenizer'))
    )
    text_encoder = WanT5EncoderModel.from_pretrained(
        os.path.join(pretrained_path, config['text_encoder_kwargs'].get('text_encoder_subpath', 'text_encoder')),
        additional_kwargs=OmegaConf.to_container(config['text_encoder_kwargs']),
        low_cpu_mem_usage=True, torch_dtype=DTYPE
    ).eval()
    
    vae = AutoencoderKLWan.from_pretrained(
        os.path.join(pretrained_path, config['vae_kwargs'].get('vae_subpath', 'vae')),
        additional_kwargs=OmegaConf.to_container(config['vae_kwargs'])
    )
    
    wav2vec_processor = Wav2Vec2Processor.from_pretrained(wav2vec_path)
    wav2vec = Wav2Vec2Model.from_pretrained(wav2vec_path).to("cpu")
    
    clip_image_encoder = CLIPModel.from_pretrained(
        os.path.join(pretrained_path, config['image_encoder_kwargs'].get('image_encoder_subpath', 'image_encoder'))
    ).eval()
    
    transformer3d = WanTransformer3DFantasyModel.from_pretrained(
        os.path.join(pretrained_path, config['transformer_additional_kwargs'].get('transformer_subpath', 'transformer')),
        transformer_additional_kwargs=OmegaConf.to_container(config['transformer_additional_kwargs']),
        low_cpu_mem_usage=False, torch_dtype=DTYPE
    )
    
    if os.path.exists(transformer_path):
        state_dict = torch.load(transformer_path, map_location="cpu")
        state_dict = state_dict.get("state_dict", state_dict)
        transformer3d.load_state_dict(state_dict, strict=False)
    
    scheduler = FlowMatchEulerDiscreteScheduler(
        **filter_kwargs(FlowMatchEulerDiscreteScheduler, OmegaConf.to_container(config['scheduler_kwargs']))
    )
    
    pipeline = WanI2VTalkingInferenceLongPipeline(
        tokenizer=tokenizer, text_encoder=text_encoder, vae=vae,
        transformer=transformer3d, clip_image_encoder=clip_image_encoder,
        scheduler=scheduler, wav2vec_processor=wav2vec_processor, wav2vec=wav2vec
    )
    
    # Apply memory mode
    gpu_mode = os.environ.get('GPU_MEMORY_MODE', 'model_cpu_offload')
    if gpu_mode == "sequential_cpu_offload":
        replace_parameters_by_name(transformer3d, ["modulation"], device=DEVICE)
        transformer3d.freqs = transformer3d.freqs.to(device=DEVICE)
        pipeline.enable_sequential_cpu_offload(device=DEVICE)
    elif gpu_mode == "model_cpu_offload_and_qfloat8":
        convert_model_weight_to_float8(transformer3d, exclude_module_name=["modulation"])
        convert_weight_dtype_wrapper(transformer3d, DTYPE)
        pipeline.enable_model_cpu_offload(device=DEVICE)
    elif gpu_mode == "model_cpu_offload":
        pipeline.enable_model_cpu_offload(device=DEVICE)
    else:
        pipeline.to(device=DEVICE)
    
    return pipeline

def generate_video(
    pipeline, image_path: str, audio_path: str,
    prompt: str = "", negative_prompt: str = "",
    width: int = 512, height: int = 512,
    num_inference_steps: int = 50, seed: int = -1,
    text_guide_scale: float = 3.0, audio_guide_scale: float = 5.0,
    guidance_scale: float = 6.0, fps: int = 25,
    clip_sample_n_frames: int = 81, overlap_window_length: int = 5,
    motion_frame: int = 25, teacache_threshold: float = 0,
    num_skip_start_steps: int = 5, output_dir: str = "outputs"
):
    """Generate avatar video from image and audio"""
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if seed < 0:
        seed = random.randint(0, np.iinfo(np.int32).max)
    
    if negative_prompt == "":
        negative_prompt = "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走"
    
    # TeaCache
    if teacache_threshold > 0:
        coefficients = get_teacache_coefficients(f"{MODEL_PATH}/Wan2.1-Fun-V1.1-1.3B-InP")
        pipeline.transformer.enable_teacache(
            coefficients, num_inference_steps, teacache_threshold,
            num_skip_start_steps=num_skip_start_steps
        )
    
    vae = pipeline.vae
    video_length = int((clip_sample_n_frames - 1) // vae.config.temporal_compression_ratio * vae.config.temporal_compression_ratio) + 1
    
    with torch.no_grad():
        input_video, input_video_mask, clip_image = get_image_to_video_latent(
            image_path, None, video_length=video_length, sample_size=[height, width]
        )
        vocal_input, _ = librosa.load(audio_path, sr=16000)
        
        sample = pipeline(
            prompt, num_frames=video_length, negative_prompt=negative_prompt,
            width=width, height=height, guidance_scale=guidance_scale,
            generator=torch.Generator().manual_seed(seed),
            num_inference_steps=num_inference_steps,
            video=input_video, mask_video=input_video_mask, clip_image=clip_image,
            text_guide_scale=text_guide_scale, audio_guide_scale=audio_guide_scale,
            vocal_input_values=vocal_input, motion_frame=motion_frame,
            fps=fps, sr=16000, cond_file_path=image_path,
            overlap_window_length=overlap_window_length, seed=seed,
            overlapping_weight_scheme="uniform", clip_length=clip_sample_n_frames
        ).videos
    
    video_path = os.path.join(output_dir, f"{timestamp}.mp4")
    save_videos_grid(sample, video_path, fps=fps)
    
    # Add audio
    output_with_audio = os.path.join(output_dir, f"{timestamp}_audio.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "quiet", "-i", video_path, "-i", audio_path,
        "-c:v", "copy", "-c:a", "aac", "-strict", "experimental", output_with_audio
    ], check=True)
    
    return output_with_audio, seed
