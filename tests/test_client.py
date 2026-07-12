import responses

from appnz_remote.client import AppNZClient, output_urls


@responses.activate
def test_generate_polls_and_returns_output(monkeypatch):
    base = "https://app.test"
    responses.post(f"{base}/api/comfy", json={"deployment": {"id": "dep"}}, status=201)
    responses.post(f"{base}/api/comfy/dep/run", json={"run": {"id": "run"}}, status=201)
    responses.get(f"{base}/api/comfy/runs/run", json={"run": {"id": "run", "status": "processing"}})
    responses.get(f"{base}/api/comfy/runs/run", json={"run": {"id": "run", "status": "succeeded", "output": {"images": [{"url": "https://cdn.test/out.png"}]}}})
    monkeypatch.setattr("time.sleep", lambda _: None)
    result = AppNZClient("pk_test", base).generate({"1": {}}, poll_interval=0)
    assert result["status"] == "succeeded"
    assert output_urls(result) == ["https://cdn.test/out.png"]
