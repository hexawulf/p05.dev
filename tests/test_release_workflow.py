"""Contract tests for .github/workflows/release.yml supply-chain and gating guarantees."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
RELEASE_YML = REPO_ROOT / ".github" / "workflows" / "release.yml"
SHA_PIN_RE = re.compile(r"^[^@]+@[0-9a-f]{40}$")


def _load_release() -> dict:
    return yaml.safe_load(RELEASE_YML.read_text(encoding="utf-8"))


def test_release_workflow_tag_trigger_only() -> None:
    wf = _load_release()
    # PyYAML parses bare `on:` as boolean True
    on_block = wf.get("on", wf.get(True))
    assert isinstance(on_block, dict)
    assert set(on_block.keys()) == {"push"}
    assert on_block["push"].get("tags") == ["v*"]
    assert "branches" not in on_block["push"]


def test_release_workflow_top_level_permissions_read_only() -> None:
    wf = _load_release()
    perms = wf.get("permissions")
    assert isinstance(perms, dict) and perms
    for scope, level in perms.items():
        assert level == "read", f"Top-level permission {scope} must be read, got {level}"


def test_release_workflow_gate_before_publish() -> None:
    wf = _load_release()
    jobs = wf["jobs"]
    assert "gate" in jobs and "publish" in jobs

    needs = jobs["publish"].get("needs")
    needs_list = [needs] if isinstance(needs, str) else list(needs or [])
    assert "gate" in needs_list, "publish job must depend on gate job"

    gate_runs = "\n".join(str(s.get("run", "")) for s in jobs["gate"]["steps"])
    for required in ("ruff check", "ruff format --check", "pytest", "tests/e2e", "pip-audit"):
        assert required in gate_runs, f"gate job missing '{required}'"

    pub_perms = jobs["publish"].get("permissions", {})
    assert pub_perms.get("contents") == "write"
    assert pub_perms.get("id-token") == "write"
    assert pub_perms.get("attestations") == "write"


def test_release_workflow_pinned_shas_and_attestation() -> None:
    wf = _load_release()
    saw_attestation = False
    for job_name, job in wf["jobs"].items():
        for step in job.get("steps", []):
            uses = step.get("uses")
            if not uses:
                continue
            assert SHA_PIN_RE.match(uses), f"{job_name}: action '{uses}' is not SHA-pinned"
            if uses.startswith("actions/checkout@"):
                assert step.get("with", {}).get("persist-credentials") is False, (
                    f"{job_name}: actions/checkout must set persist-credentials: false"
                )
            if uses.startswith("actions/attest-build-provenance@"):
                saw_attestation = True
    assert saw_attestation, "release.yml must include actions/attest-build-provenance"
