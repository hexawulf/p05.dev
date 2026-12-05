"""Static & CSP tests for CSV export buttons and RFC 4180 + formula-safe helper."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_csv_export_buttons_present_in_all_workspaces() -> None:
    html = (REPO_ROOT / "static" / "index.html").read_text(encoding="utf-8")
    for btn_id in ("exp-export-csv", "inf-export-csv", "fit-export-csv", "sim-export-csv"):
        assert f'id="{btn_id}"' in html, f"Missing CSV button #{btn_id}"


def test_csv_helper_exports_and_formula_guard() -> None:
    js = (REPO_ROOT / "static" / "js" / "api.js").read_text(encoding="utf-8")
    assert "export function toCsv(" in js
    assert "export function downloadCsv(" in js
    assert "/^[=+\\-@\\t\\r]/" in js
