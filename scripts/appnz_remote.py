from __future__ import annotations

import io
import os

import gradio as gr
import requests
from PIL import Image

from appnz_remote.client import AppNZClient, output_urls
from appnz_remote.workflow import SAMPLERS, txt2img_workflow


def generate(
    api_key, base_url, hardware, mode, prompt, negative, checkpoint, seed, steps,
    cfg, width, height, sampler, batch_size, progress=gr.Progress(),
):
    progress(0.02, desc="Preparing workflow")
    workflow = txt2img_workflow(
        prompt=prompt,
        negative_prompt=negative,
        checkpoint=checkpoint,
        seed=int(seed),
        steps=int(steps),
        cfg_scale=float(cfg),
        width=int(width),
        height=int(height),
        sampler=sampler,
        batch_size=int(batch_size),
    )
    client = AppNZClient(api_key, base_url)
    run = client.generate(
        workflow,
        hardware=hardware,
        mode=mode,
        progress=lambda status: progress(0.15, desc=f"Remote GPU: {status or 'starting'}"),
    )
    urls = output_urls(run.get("output"))
    if not urls:
        return [], f"Run {run.get('id')} succeeded but returned no image URL. Add SaveImage or inspect app.nz/comfy."
    images = []
    for url in urls:
        response = requests.get(url, timeout=120)
        response.raise_for_status()
        images.append(Image.open(io.BytesIO(response.content)).copy())
    progress(1, desc="Complete")
    return images, f"Run {run.get('id')} · {run.get('runMs', 0)} ms · {run.get('tier', mode)} · {hardware}"


def on_ui_tabs():
    with gr.Blocks(analytics_enabled=False) as tab:
        gr.Markdown("## app.nz Remote GPU\nRun txt2img remotely while AUTOMATIC1111 stays local.")
        with gr.Row():
            api_key = gr.Textbox(label="app.nz API key", value=os.getenv("APPNZ_API_KEY", ""), type="password")
            base_url = gr.Textbox(label="Base URL", value=os.getenv("APPNZ_BASE_URL", "https://app.nz"))
        with gr.Row():
            hardware = gr.Dropdown(
                ["gpu-rtx3090", "gpu-rtx4090", "gpu-a40", "gpu-l40s", "gpu-a100", "gpu-h100"],
                value="gpu-rtx4090", label="Machine",
            )
            mode = gr.Radio(["serverless", "auto", "pod"], value="serverless", label="Execution")
            checkpoint = gr.Textbox(value="RealVisXL_V4.0.safetensors", label="Remote checkpoint filename")
        prompt = gr.Textbox(lines=3, label="Prompt")
        negative = gr.Textbox(lines=2, value="blurry, low quality, artifacts", label="Negative prompt")
        with gr.Row():
            sampler = gr.Dropdown(list(SAMPLERS), value="DPM++ 2M Karras", label="Sampler")
            steps = gr.Slider(1, 80, value=28, step=1, label="Steps")
            cfg = gr.Slider(1, 20, value=7, step=0.5, label="CFG")
            seed = gr.Number(value=-1, precision=0, label="Seed (-1 random)")
        with gr.Row():
            width = gr.Slider(512, 2048, value=1024, step=64, label="Width")
            height = gr.Slider(512, 2048, value=1024, step=64, label="Height")
            batch_size = gr.Slider(1, 4, value=1, step=1, label="Batch")
        submit = gr.Button("Generate on app.nz", variant="primary")
        gallery = gr.Gallery(label="Remote outputs", columns=2, object_fit="contain")
        status = gr.Textbox(label="Run status", interactive=False)
        submit.click(
            generate,
            [api_key, base_url, hardware, mode, prompt, negative, checkpoint, seed, steps, cfg, width, height, sampler, batch_size],
            [gallery, status],
        )
    return [(tab, "app.nz Remote", "appnz_remote")]


try:
    from modules import script_callbacks

    script_callbacks.on_ui_tabs(on_ui_tabs)
except ImportError:
    # Allows the transport/workflow modules to be tested outside webui.
    pass
