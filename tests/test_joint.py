"""Unit and integration tests for vendored JointDist (merged from hexawulf/probplots)."""

from __future__ import annotations

import math
import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app.api import app


def test_import_and_joint_api_without_probplots_dir() -> None:
    """App must compute real (non-stub) /api/joint with no sibling probplots dir or env vars."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PROBPLOTS_")}
    env["OPENBLAS_NUM_THREADS"] = "1"
    code = (
        "from fastapi.testclient import TestClient; "
        "from app.api import app; "
        "r = TestClient(app).get('/api/joint?pairs=0,0,0.1;0,1,0.2;1,0,0.3;1,1,0.4'); "
        "assert r.status_code == 200, r.text; "
        "d = r.json(); "
        "assert 'stub' not in d; "
        "assert abs(d['Cov'] - (-0.02)) < 1e-12; "
        "print('OK')"
    )
    proc = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"stderr: {proc.stderr}\nstdout: {proc.stdout}"
    assert proc.stdout.strip() == "OK"


def test_joint_dist_hand_computed_dependent() -> None:
    from app.stats.joint import JointDist, compute_joint_stats

    # X in {0, 1}, Y in {0, 1}:
    # P(0,0)=0.1, P(0,1)=0.2 -> fX(0)=0.3
    # P(1,0)=0.3, P(1,1)=0.4 -> fX(1)=0.7
    # fY(0)=0.4, fY(1)=0.6
    # E[X]=0.7, E[Y]=0.6, E[XY]=0.4
    # Var(X)=0.7-0.49=0.21, Var(Y)=0.6-0.36=0.24
    # Cov(X,Y)=0.4-0.42=-0.02
    # Corr(X,Y)=-0.02 / sqrt(0.21 * 0.24)
    pmf = {(0.0, 0.0): 0.1, (0.0, 1.0): 0.2, (1.0, 0.0): 0.3, (1.0, 1.0): 0.4}
    jd = JointDist(pmf)

    assert math.isclose(jd.fx[0.0], 0.3, rel_tol=1e-12)
    assert math.isclose(jd.fx[1.0], 0.7, rel_tol=1e-12)
    assert math.isclose(jd.fy[0.0], 0.4, rel_tol=1e-12)
    assert math.isclose(jd.fy[1.0], 0.6, rel_tol=1e-12)
    assert jd.is_independent() is False

    ex, ey = jd.E()
    assert math.isclose(ex, 0.7, rel_tol=1e-12)
    assert math.isclose(ey, 0.6, rel_tol=1e-12)
    assert math.isclose(jd.EXY(), 0.4, rel_tol=1e-12)

    vx, vy = jd.Var()
    assert math.isclose(vx, 0.21, rel_tol=1e-12)
    assert math.isclose(vy, 0.24, rel_tol=1e-12)
    assert math.isclose(jd.Cov(), -0.02, rel_tol=1e-12)
    assert math.isclose(jd.Corr(), -0.02 / math.sqrt(0.21 * 0.24), rel_tol=1e-12)

    cx = jd.conditional_x_given_y(0.0)
    assert math.isclose(cx[0.0], 0.25, rel_tol=1e-12)
    assert math.isclose(cx[1.0], 0.75, rel_tol=1e-12)

    cy = jd.conditional_y_given_x(0.0)
    assert math.isclose(cy[0.0], 1.0 / 3.0, rel_tol=1e-12)
    assert math.isclose(cy[1.0], 2.0 / 3.0, rel_tol=1e-12)

    out = compute_joint_stats(pmf)
    assert out["support_X"] == [0.0, 1.0]
    assert out["support_Y"] == [0.0, 1.0]
    assert out["independent"] is False
    assert math.isclose(out["E"]["EX"], 0.7, rel_tol=1e-12)
    assert math.isclose(out["Var"]["VarY"], 0.24, rel_tol=1e-12)
    assert math.isclose(out["Cov"], -0.02, rel_tol=1e-12)


def test_joint_dist_independent_and_zero_variance() -> None:
    from app.stats.joint import JointDist, compute_joint_stats

    indep = {(0.0, 0.0): 0.12, (0.0, 1.0): 0.18, (1.0, 0.0): 0.28, (1.0, 1.0): 0.42}
    jd = JointDist(indep)
    assert jd.is_independent() is True
    assert abs(jd.Cov()) < 1e-12
    assert abs(jd.Corr()) < 1e-12

    # Degenerate X=1 always -> Var(X)=0 -> Corr() raises, as_dict()["Corr"] is None
    degen = {(1.0, 0.0): 0.4, (1.0, 1.0): 0.6}
    jd_deg = JointDist(degen)
    assert jd_deg.is_independent() is True
    with pytest.raises(ZeroDivisionError):
        jd_deg.Corr()
    assert compute_joint_stats(degen)["Corr"] is None


def test_joint_dist_invalid_pmf_and_zero_prob_conditional() -> None:
    from app.stats.joint import JointDist

    with pytest.raises(ValueError, match="negative"):
        JointDist({(0.0, 0.0): -0.1, (1.0, 1.0): 1.1})

    with pytest.raises(ValueError, match="sum to 1"):
        JointDist({(0.0, 0.0): 0.3, (1.0, 1.0): 0.3})

    jd = JointDist({(0.0, 0.0): 0.5, (1.0, 1.0): 0.5})
    with pytest.raises(ZeroDivisionError):
        jd.conditional_x_given_y(99.0)
    with pytest.raises(ZeroDivisionError):
        jd.conditional_y_given_x(99.0)


def test_api_joint_route_real_values() -> None:
    client = TestClient(app)
    r = client.get("/api/joint?pairs=0,0,0.1;0,1,0.2;1,0,0.3;1,1,0.4")
    assert r.status_code == 200
    d = r.json()
    assert "stub" not in d
    assert math.isclose(d["Cov"], -0.02, rel_tol=1e-12)
    assert math.isclose(d["conditionals"]["X_given_Y"]["0"]["1"], 0.75, rel_tol=1e-12)
