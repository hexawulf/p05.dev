"""Discrete bivariate joint distribution helper.

Vendored from hexawulf/probplots@45af93b, merged in 1.1.0.
"""

from __future__ import annotations

import math
from typing import Any

Prob = float
JointPMF = dict[tuple[float, float], Prob]


class JointDist:
    """Discrete joint PMF {(x, y): p} with marginals, conditionals, independence, and moments."""

    def __init__(self, joint: JointPMF, tol: float = 1e-12) -> None:
        self.joint: JointPMF = {k: float(v) for k, v in joint.items()}
        self.tol: float = tol
        self._xs: list[float] = sorted({x for (x, _) in joint})
        self._ys: list[float] = sorted({y for (_, y) in joint})
        self._validate()
        self.fx: dict[float, Prob] = self._marginal_x()
        self.fy: dict[float, Prob] = self._marginal_y()

    # ---------- core checks ----------
    def _validate(self) -> None:
        if any(p < -self.tol for p in self.joint.values()):
            raise ValueError("Joint PMF has negative probabilities.")
        total = sum(self.joint.values())
        if abs(total - 1.0) > 1e-10:
            raise ValueError(f"Joint PMF must sum to 1 (got {total:.12g}).")

    # ---------- marginals ----------
    def _marginal_x(self) -> dict[float, Prob]:
        out: dict[float, Prob] = {x: 0.0 for x in self._xs}
        for (x, _), p in self.joint.items():
            out[x] += p
        return out

    def _marginal_y(self) -> dict[float, Prob]:
        out: dict[float, Prob] = {y: 0.0 for y in self._ys}
        for (_, y), p in self.joint.items():
            out[y] += p
        return out

    # ---------- conditionals ----------
    def conditional_x_given_y(self, y: float) -> dict[float, Prob]:
        py = self.fy.get(y, 0.0)
        if py <= self.tol:
            raise ZeroDivisionError("P(Y=y)=0; conditional undefined.")
        return {x: self.joint.get((x, y), 0.0) / py for x in self._xs}

    def conditional_y_given_x(self, x: float) -> dict[float, Prob]:
        px = self.fx.get(x, 0.0)
        if px <= self.tol:
            raise ZeroDivisionError("P(X=x)=0; conditional undefined.")
        return {y: self.joint.get((x, y), 0.0) / px for y in self._ys}

    # ---------- independence test ----------
    def is_independent(self) -> bool:
        for (x, y), p in self.joint.items():
            if abs(p - self.fx[x] * self.fy[y]) > 1e-9:
                return False
        for x in self._xs:
            for y in self._ys:
                p = self.joint.get((x, y), 0.0)
                if abs(p - self.fx[x] * self.fy[y]) > 1e-9:
                    return False
        return True

    # ---------- expectations & moments ----------
    def E(self) -> tuple[float, float]:
        ex = sum(x * px for x, px in self.fx.items())
        ey = sum(y * py for y, py in self.fy.items())
        return ex, ey

    def EXY(self) -> float:
        return sum(x * y * p for (x, y), p in self.joint.items())

    def Var(self) -> tuple[float, float]:
        ex, ey = self.E()
        ex2 = sum((x**2) * px for x, px in self.fx.items())
        ey2 = sum((y**2) * py for y, py in self.fy.items())
        return (ex2 - ex**2, ey2 - ey**2)

    def Cov(self) -> float:
        ex, ey = self.E()
        return self.EXY() - ex * ey

    def Corr(self) -> float:
        vx, vy = self.Var()
        if vx <= self.tol or vy <= self.tol:
            raise ZeroDivisionError("Zero variance; correlation undefined.")
        return self.Cov() / math.sqrt(vx * vy)

    # ---------- JSON-friendly dump ----------
    def as_dict(self) -> dict[str, Any]:
        vx, vy = self.Var()
        corr: float | None = None
        if vx > self.tol and vy > self.tol:
            corr = self.Corr()
        ex, ey = self.E()
        return {
            "support_X": self._xs,
            "support_Y": self._ys,
            "joint": [{"x": x, "y": y, "p": p} for (x, y), p in sorted(self.joint.items())],
            "marginal_X": self.fx,
            "marginal_Y": self.fy,
            "independent": self.is_independent(),
            "E": {"EX": ex, "EY": ey},
            "Var": {"VarX": vx, "VarY": vy},
            "Cov": self.Cov(),
            "Corr": corr,
        }


def compute_joint_stats(joint: JointPMF) -> dict[str, Any]:
    """Compute JSON-friendly marginals, independence, and moments for a discrete joint PMF."""
    return JointDist(joint).as_dict()
