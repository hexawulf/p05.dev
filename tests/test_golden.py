"""Golden regression tests for all v1 routes and v2 OpenAPI paths (recorded on main)."""

import io
import json
import math
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.api import APP_VERSION, app

client = TestClient(app)
GOLDEN_DIR = Path(__file__).resolve().parent / "golden"
V1_FIXTURE = json.loads((GOLDEN_DIR / "v1_routes.json").read_text(encoding="utf-8"))
V2_PATHS_FIXTURE = json.loads((GOLDEN_DIR / "v2_openapi_paths.json").read_text(encoding="utf-8"))
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _assert_close(actual: Any, expected: Any, path: str = "$") -> None:
    if isinstance(expected, bool):
        assert actual is expected, f"{path}: expected {expected!r}, got {actual!r}"
    elif isinstance(expected, int):
        assert actual == expected, f"{path}: expected {expected!r}, got {actual!r}"
    elif isinstance(expected, float):
        assert isinstance(actual, (int, float)) and not isinstance(actual, bool), (
            f"{path}: expected float, got {actual!r}"
        )
        assert math.isclose(float(actual), expected, rel_tol=1e-12, abs_tol=1e-15), (
            f"{path}: expected {expected!r}, got {actual!r}"
        )
    elif isinstance(expected, dict):
        assert isinstance(actual, dict), f"{path}: expected dict, got {type(actual)}"
        assert set(actual.keys()) == set(expected.keys()), f"{path}: key mismatch {set(actual)} != {set(expected)}"
        for key in expected:
            _assert_close(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, list):
        assert isinstance(actual, list), f"{path}: expected list, got {type(actual)}"
        assert len(actual) == len(expected), f"{path}: len mismatch {len(actual)} != {len(expected)}"
        for idx, (a_item, e_item) in enumerate(zip(actual, expected, strict=True)):
            _assert_close(a_item, e_item, f"{path}[{idx}]")
    else:
        assert actual == expected, f"{path}: expected {expected!r}, got {actual!r}"


@pytest.mark.parametrize("case", V1_FIXTURE["json_routes"], ids=lambda c: c["id"])
def test_v1_json_golden(case: dict[str, Any]) -> None:
    resp = client.get(case["url"])
    assert resp.status_code == case["status"]
    assert resp.headers["content-type"].split(";")[0].strip() == case["content_type"]
    actual = resp.json()
    expected = dict(case["body"])
    if case["id"] == "about":
        assert actual["version"] == APP_VERSION
        expected["version"] = APP_VERSION
    _assert_close(actual, expected, case["id"])


@pytest.mark.parametrize("case", V1_FIXTURE["png_routes"], ids=lambda c: c["id"])
def test_v1_png_golden(case: dict[str, Any]) -> None:
    resp = client.get(case["url"])
    assert resp.status_code == case["status"]
    assert resp.headers["content-type"].split(";")[0].strip() == case["content_type"]
    assert resp.content.startswith(PNG_SIGNATURE)
    img = Image.open(io.BytesIO(resp.content))
    img.load()
    assert img.width > 100 and img.height > 100
    assert abs(img.width - case["width"]) <= 40, f"{case['id']}: width {img.width} vs {case['width']}"
    assert abs(img.height - case["height"]) <= 40, f"{case['id']}: height {img.height} vs {case['height']}"


def test_v2_openapi_paths_preserved() -> None:
    schema = client.get("/openapi.json").json()
    actual_v2 = {p for p in schema["paths"] if p.startswith("/api/v2/")}
    expected_v2 = set(V2_PATHS_FIXTURE["v2_paths"])
    assert expected_v2 <= actual_v2, f"Missing v2 paths: {expected_v2 - actual_v2}"
