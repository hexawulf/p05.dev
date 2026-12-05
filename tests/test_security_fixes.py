"""Security audit regression tests (SEC-001 through SEC-006)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api import app

client = TestClient(app)
REPO_ROOT = Path(__file__).resolve().parent.parent


def test_sec001_png_export_bounds() -> None:
    # Oversized curve (> 2000 points) must be rejected with 422
    r_pts = client.post(
        "/api/v2/export/png",
        json={
            "kind": "curve",
            "title": "DoS",
            "payload": {"curves": [{"x": list(range(2500)), "y": [0.1] * 2500}]},
        },
    )
    assert r_pts.status_code == 422

    # Oversized heatmap matrix (> 20x20) must be rejected with 422
    r_mat = client.post(
        "/api/v2/export/png",
        json={
            "kind": "heatmap",
            "title": "DoS",
            "payload": {"matrix": [[0.01] * 25 for _ in range(25)]},
        },
    )
    assert r_mat.status_code == 422


def test_sec002_joint_pairs_dos_cap() -> None:
    # > 20 distinct X values must be rejected with 400
    pairs = ";".join(f"{i},0,{1.0 / 25:.12f}" for i in range(25))
    r = client.get(f"/api/joint?pairs={pairs}")
    assert r.status_code == 400

    # > 400 triples must be rejected with 400
    big_pairs = ";".join(f"0,0,{1.0 / 450:.12f}" for _ in range(450))
    r2 = client.get(f"/plot/heat/joint?pairs={big_pairs}")
    assert r2.status_code == 400


def test_sec003_chisq_col_cap_and_anova_raw_cap() -> None:
    # 25 columns (> 20) in contingency table must be rejected with 422
    r_chi = client.post(
        "/api/v2/inference/chisq",
        json={"mode": "independence", "table": [[10] * 25, [10] * 25]},
    )
    assert r_chi.status_code == 422

    # Oversized raw group text (> 200,000 chars) in ANOVA must be rejected with 422
    r_anova = client.post(
        "/api/v2/inference/anova",
        json={
            "input_mode": "raw",
            "groups_raw": [
                {"label": "A", "values": "1, " * 80_000},
                {"label": "B", "values": "1, 2, 3"},
            ],
        },
    )
    assert r_anova.status_code == 422


def test_sec004_nginx_no_credentialed_cors() -> None:
    nginx = (REPO_ROOT / "nginx-probplots.piapps.dev").read_text(encoding="utf-8")
    assert "Access-Control-Allow-Credentials" not in nginx
    assert "p05\\.dev" in nginx


def test_sec005_csp_on_api_and_healthz() -> None:
    for path in ("/healthz", "/about", "/api/norm/cdf?x=0&mu=0&sigma=1", "/api/v2/dist/catalog"):
        r = client.get(path)
        assert r.status_code == 200
        csp = r.headers.get("content-security-policy", "")
        assert "default-src 'none'" in csp and "frame-ancestors 'none'" in csp, f"{path}: {csp}"
    assert client.get("/docs").status_code == 200


def test_sec006_no_operator_home_paths_in_service_or_scripts() -> None:
    for rel in ("probplots-web.service", "scripts/make-systemd.sh", "scripts/install.sh", "scripts/run-dev.sh"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "/home/" not in text, f"hard-coded home directory found in {rel}"
