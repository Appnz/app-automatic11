# app-automatic11

An open-source AUTOMATIC1111 extension that sends txt2img inference to app.nz
serverless GPUs. The WebUI stays on your laptop; RealVisXL V4 runs on a remote
24 GB RTX 4090 (or a cheaper machine you select).

[Create an app.nz API key](https://app.nz/api-keys) · [Open Comfy hosting](https://app.nz/comfy)

The repository name is intentionally short; it supports
[AUTOMATIC1111/stable-diffusion-webui](https://github.com/AUTOMATIC1111/stable-diffusion-webui).

## Features

- Adds an **app.nz Remote** tab to AUTOMATIC1111.
- Maps prompt, negative prompt, seed, dimensions, batch, sampler, steps, and CFG
  to a remote Comfy API workflow.
- Defaults to `RealVisXL_V4.0.safetensors` on `gpu-rtx4090`.
- Offers serverless scale-to-zero, automatic routing, or a pinned pod.
- Downloads only finished images to the gallery. Model weights and CUDA do not
  need to be installed locally.
- Reuses identical deployments for a running WebUI session.

Both this extension and `app-comfyui-server` use the same app.nz worker image,
model mirror, GPU router, and billing records. This makes the hosting pool more
cost-effective: a cached RealVisXL checkpoint serves both frontends and idle
serverless workers scale to zero.

## Install

In AUTOMATIC1111, open **Extensions → Install from URL** and enter:

```text
https://github.com/Appnz/app-automatic11
```

Click **Install**, then **Apply and restart UI**. Alternatively:

```bash
cd stable-diffusion-webui/extensions
git clone https://github.com/Appnz/app-automatic11
```

Open **app.nz Remote**, paste a key from `https://app.nz/api-keys`, select a
machine, and generate. On a personal server, avoid putting the key in the UI:

```bash
export APPNZ_API_KEY=pk_live_replace_me
export APPNZ_BASE_URL=https://app.nz
./webui.sh
```

The key is sent only from the extension backend to the configured base URL.
Use HTTPS. Do not share a WebUI process configured with your key with untrusted
users.

## RealVisXL V4 acceptance test on a RunPod RTX 4090

Use this reproducible first inference:

| Setting | Value |
|---|---|
| Machine | `gpu-rtx4090` |
| Execution | `pod` |
| Checkpoint | `RealVisXL_V4.0.safetensors` |
| Prompt | `editorial photograph of a red-haired astronaut in a glass greenhouse, natural skin texture, golden hour, 85mm lens` |
| Negative | `blurry, low quality, plastic skin, extra fingers, artifacts` |
| Size | 1024 × 1024 |
| Sampler | DPM++ 2M Karras |
| Steps / CFG | 28 / 7 |
| Seed | 20260712 |

Then:

1. Click **Generate on app.nz** and leave the tab open during the cold start.
2. Confirm a real PNG appears and the status shows a run id, non-zero runtime,
   `pod`, and `gpu-rtx4090`.
3. Open [app.nz Comfy hosting](https://app.nz/comfy), find the
   `automatic1111-*` deployment, and confirm its hardware is RTX 4090 and the
   run succeeded.
4. Repeat without changing any setting. The extension should reuse the
   deployment, and the warm run should be materially faster.
5. Change the seed and confirm the output changes. Restore the original seed
   and confirm deterministic settings reproduce the composition within the
   worker/runtime's normal determinism limits.
6. Sleep or delete the deployment after the test so the pod stops billing.

The first request may download and cache roughly 6.9 GB. That cold start is not
representative of warm inference. Use `serverless` for occasional work and
`pod` for an interactive batch. A 3090 is often the best cost choice for queued
SDXL; a 4090 is the better latency choice.

## Local automated tests

No GPU, WebUI clone, or paid request is needed:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e '.[test]'
ruff check .
pytest -q
```

Tests verify AUTOMATIC1111-to-Comfy setting translation, RealVisXL model
selection, input validation, deployment creation, polling, and output URL
handling with a mocked app.nz API.

## Docker smoke environment

```bash
APPNZ_API_KEY=pk_live_replace_me docker compose up --build
# open http://localhost:7860 and select app.nz Remote
```

The container is for extension/UI compatibility testing. Remote generation
does not require a local NVIDIA GPU. Upstream WebUI startup requirements can
change; for the most faithful test, install this extension in the exact
AUTOMATIC1111 revision you already use.

## API flow

```text
AUTOMATIC1111 fields
  → stock Comfy SDXL graph
  → POST /api/comfy (RealVisXL + hardware + routing mode)
  → POST /api/comfy/{deployment}/run
  → GET /api/comfy/runs/{run}
  → app.nz CDN image → AUTOMATIC1111 gallery
```

The extension does not monkey-patch AUTOMATIC1111's local txt2img queue. Its
separate tab makes it explicit which jobs consume remote paid compute and keeps
compatibility across WebUI releases.

## Limitations

- Initial release supports txt2img. img2img, hires fix, ControlNet extensions,
  LoRAs, and AUTOMATIC1111 scripts are not silently translated.
- The remote checkpoint is identified by its Comfy filename, not the local
  AUTOMATIC1111 title/hash.
- Custom samplers fall back to DPM++ 2M Karras until mapped in
  `appnz_remote/workflow.py`.
- The backend must be able to download app.nz CDN outputs.

## Troubleshooting

- **401:** rotate/re-enter the API key; do not include quotes.
- **Unknown GPU:** choose a value from the machine dropdown.
- **Missing checkpoint:** keep the exact `RealVisXL_V4.0.safetensors` filename
  or use a model mirrored in app.nz Comfy hosting.
- **Run succeeds but gallery is empty:** inspect its output in app.nz and ensure
  the workflow's `SaveImage` output was uploaded.
- **Long first run:** wait for the RunPod pod and model mirror. Compare the
  second run before judging latency.
- **Out of credits/capacity:** add app.nz credit or choose `serverless` / RTX
  3090. Failed provisioning should not be retried in a tight loop.

MIT licensed. Issues and PRs should include the WebUI commit, selected machine,
routing mode, and sanitized app.nz run id.
