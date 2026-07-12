from __future__ import annotations

from typing import Any


SAMPLERS = {
    "DPM++ 2M Karras": ("dpmpp_2m", "karras"),
    "DPM++ SDE Karras": ("dpmpp_sde", "karras"),
    "Euler a": ("euler_ancestral", "normal"),
    "Euler": ("euler", "normal"),
}


def txt2img_workflow(
    *,
    prompt: str,
    negative_prompt: str = "",
    seed: int = -1,
    steps: int = 28,
    cfg_scale: float = 7.0,
    width: int = 1024,
    height: int = 1024,
    sampler: str = "DPM++ 2M Karras",
    batch_size: int = 1,
    checkpoint: str = "RealVisXL_V4.0.safetensors",
) -> dict[str, Any]:
    if not prompt.strip():
        raise ValueError("prompt is required")
    if width % 8 or height % 8 or not (64 <= width <= 4096 and 64 <= height <= 4096):
        raise ValueError("width and height must be multiples of 8 between 64 and 4096")
    if not 1 <= steps <= 150:
        raise ValueError("steps must be between 1 and 150")
    if not 1 <= batch_size <= 8:
        raise ValueError("batch size must be between 1 and 8")
    sampler_name, scheduler = SAMPLERS.get(sampler, SAMPLERS["DPM++ 2M Karras"])
    resolved_seed = int(seed)
    if resolved_seed < 0:
        import secrets

        resolved_seed = secrets.randbelow(2**63 - 1)
    return {
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
        "5": {
            "class_type": "EmptyLatentImage",
            "inputs": {"width": int(width), "height": int(height), "batch_size": int(batch_size)},
        },
        "6": {
            "class_type": "CLIPTextEncode",
            "_meta": {"title": "positive"},
            "inputs": {"text": prompt, "clip": ["4", 1]},
        },
        "7": {
            "class_type": "CLIPTextEncode",
            "_meta": {"title": "negative"},
            "inputs": {"text": negative_prompt, "clip": ["4", 1]},
        },
        "3": {
            "class_type": "KSampler",
            "inputs": {
                "seed": resolved_seed,
                "steps": int(steps),
                "cfg": float(cfg_scale),
                "sampler_name": sampler_name,
                "scheduler": scheduler,
                "denoise": 1.0,
                "model": ["4", 0],
                "positive": ["6", 0],
                "negative": ["7", 0],
                "latent_image": ["5", 0],
            },
        },
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {
            "class_type": "SaveImage",
            "inputs": {"filename_prefix": "appnz-automatic1111", "images": ["8", 0]},
        },
    }
