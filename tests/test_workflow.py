import pytest

from appnz_remote.workflow import txt2img_workflow


def test_realvisxl_workflow_maps_automatic1111_settings():
    workflow = txt2img_workflow(
        prompt="cinematic portrait",
        negative_prompt="blurry",
        seed=42,
        steps=30,
        cfg_scale=6.5,
        width=1024,
        height=768,
        sampler="DPM++ 2M Karras",
    )
    assert workflow["4"]["inputs"]["ckpt_name"] == "RealVisXL_V4.0.safetensors"
    expected = {
        "seed": 42, "steps": 30, "cfg": 6.5, "sampler_name": "dpmpp_2m", "scheduler": "karras"
    }
    assert expected.items() <= workflow["3"]["inputs"].items()
    assert workflow["5"]["inputs"]["height"] == 768
    assert workflow["9"]["class_type"] == "SaveImage"


def test_rejects_invalid_dimensions():
    with pytest.raises(ValueError, match="multiples of 8"):
        txt2img_workflow(prompt="test", width=1023)
