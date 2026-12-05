"""Playwright E2E fixtures starting a local uvicorn server on 127.0.0.1:8099."""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
E2E_HOST = "127.0.0.1"
E2E_PORT = 8099
E2E_URL = f"http://{E2E_HOST}:{E2E_PORT}"


def _wait_ready(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/healthz", timeout=1) as resp:
                if resp.status == 200:
                    return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError(f"uvicorn did not become ready at {url}")


@pytest.fixture(scope="session")
def live_server() -> Iterator[str]:
    env = os.environ.copy()
    env["OPENBLAS_NUM_THREADS"] = "1"
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.api:app",
            "--host",
            E2E_HOST,
            "--port",
            str(E2E_PORT),
            "--log-level",
            "warning",
        ],
        cwd=str(REPO_ROOT),
        env=env,
    )
    try:
        _wait_ready(E2E_URL)
        yield E2E_URL
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
