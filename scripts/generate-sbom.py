#!/usr/bin/env python3
"""Generate a deterministic CycloneDX 1.5 JSON SBOM from a hash-locked requirements.lock file."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

_PKG_RE = re.compile(r"^([A-Za-z0-9_.-]+)==([^\s\\]+)")
_HASH_RE = re.compile(r"--hash=sha256:([0-9a-f]{64})")


def parse_lock(lock_path: Path) -> list[dict]:
    components: list[dict] = []
    cur: dict | None = None
    for raw in lock_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m_pkg = _PKG_RE.match(line)
        if m_pkg:
            name, version = m_pkg.group(1), m_pkg.group(2)
            purl = f"pkg:pypi/{name.lower()}@{version}"
            cur = {
                "type": "library",
                "name": name,
                "version": version,
                "purl": purl,
                "bom-ref": purl,
                "hashes": [],
            }
            components.append(cur)
        for digest in _HASH_RE.findall(line):
            if cur is not None:
                cur["hashes"].append({"alg": "SHA-256", "content": digest})
    return components


def build_sbom(lock_path: Path, app_version: str) -> dict:
    components = parse_lock(lock_path)
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {
                "type": "application",
                "name": "p05.dev",
                "version": app_version,
                "purl": f"pkg:github/hexawulf/p05.dev@v{app_version}",
            }
        },
        "components": components,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate CycloneDX 1.5 SBOM from requirements.lock")
    parser.add_argument("--lock", type=Path, required=True, help="Path to requirements.lock")
    parser.add_argument("--version", required=True, help="Application version (without leading v)")
    parser.add_argument("--out", type=Path, required=True, help="Output .cdx.json path")
    args = parser.parse_args()

    sbom = build_sbom(args.lock, args.version)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(sbom, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
