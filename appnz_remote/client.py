from __future__ import annotations

import hashlib
import json
import os
import time
from typing import Any, Callable

import requests


class AppNZError(RuntimeError):
    pass


class AppNZClient:
    def __init__(self, api_key: str = "", base_url: str = "", *, session: requests.Session | None = None):
        self.api_key = (api_key or os.getenv("APPNZ_API_KEY", "")).strip()
        self.base_url = (base_url or os.getenv("APPNZ_BASE_URL", "https://app.nz")).rstrip("/")
        self.session = session or requests.Session()
        self._deployment_ids: dict[str, str] = {}

    def request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        if not self.api_key:
            raise AppNZError("Set APPNZ_API_KEY or enter an API key in the app.nz Remote tab.")
        try:
            response = self.session.request(
                method,
                self.base_url + path,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "User-Agent": "app-automatic11/0.1",
                },
                timeout=60,
                **kwargs,
            )
        except requests.RequestException as exc:
            raise AppNZError(f"Could not reach app.nz: {exc}") from exc
        try:
            body = response.json()
        except ValueError:
            body = {}
        if response.status_code >= 400:
            message = body.get("error") or body.get("message") or response.text[:300]
            raise AppNZError(f"app.nz returned HTTP {response.status_code}: {message}")
        if not isinstance(body, dict):
            raise AppNZError("app.nz returned an invalid response")
        return body

    def ensure_deployment(self, workflow: dict[str, Any], hardware: str, mode: str) -> str:
        digest = hashlib.sha256(
            json.dumps([workflow, hardware, mode], sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        if digest in self._deployment_ids:
            return self._deployment_ids[digest]
        body = self.request(
            "POST",
            "/api/comfy",
            json={
                "name": f"automatic1111-{digest[:8]}",
                "description": "Created by app-automatic11",
                "workflow": workflow,
                "apiInputs": [],
                "hardware": hardware,
                "mode": mode,
                "idleSeconds": 30,
            },
        )
        deployment_id = str(body.get("deployment", {}).get("id", ""))
        if not deployment_id:
            raise AppNZError("app.nz did not return a deployment id")
        self._deployment_ids[digest] = deployment_id
        return deployment_id

    def generate(
        self,
        workflow: dict[str, Any],
        *,
        hardware: str = "gpu-rtx4090",
        mode: str = "serverless",
        timeout: float = 1800,
        poll_interval: float = 2,
        progress: Callable[[str], None] | None = None,
    ) -> dict[str, Any]:
        deployment_id = self.ensure_deployment(workflow, hardware, mode)
        queued = self.request("POST", f"/api/comfy/{deployment_id}/run", json={"inputs": {}})
        run_id = str(queued.get("run", {}).get("id", ""))
        if not run_id:
            raise AppNZError("app.nz did not return a run id")
        deadline = time.monotonic() + timeout
        last_status = ""
        while time.monotonic() < deadline:
            run = self.request("GET", f"/api/comfy/runs/{run_id}").get("run", {})
            status = str(run.get("status", "")).lower()
            if status != last_status and progress:
                progress(status)
            last_status = status
            if status == "succeeded":
                return run
            if status in {"failed", "cancelled", "timed_out"}:
                raise AppNZError(str(run.get("error") or f"remote run {status}"))
            time.sleep(poll_interval)
        raise AppNZError(f"remote run {run_id} timed out")


def output_urls(value: Any) -> list[str]:
    urls: list[str] = []
    if isinstance(value, str) and value.startswith(("http://", "https://")):
        urls.append(value)
    elif isinstance(value, dict):
        for child in value.values():
            urls.extend(output_urls(child))
    elif isinstance(value, list):
        for child in value:
            urls.extend(output_urls(child))
    return list(dict.fromkeys(urls))
