"""Thin v1 compatibility probability & inequality wrappers backed by scipy.stats / app.stats."""

from __future__ import annotations

import math

from scipy import stats

from .stats.distributions import _build_frozen


def _chk(cond: bool, msg: str) -> None:
    if not cond:
        raise ValueError(msg)


def _chk_finite(*pairs: tuple[float, str]) -> None:
    for val, name in pairs:
        _chk(math.isfinite(val), f"{name} must be finite")


def _chk_binom(n: int, p: float, min_n: int = 1) -> None:
    _chk(isinstance(n, int) and n >= min_n, f"n must be integer >= {min_n}")
    _chk_finite((p, "p"))
    _chk(0.0 <= p <= 1.0, "p must be in [0,1]")


def _chk_pois(lam: float) -> None:
    _chk_finite((lam, "lam"))
    _chk(lam > 0.0, "lambda must be > 0")


def _chk_geom(p: float, k: int) -> None:
    _chk_finite((p, "p"))
    _chk(0.0 < p <= 1.0, "p must be in (0,1]")
    _chk(isinstance(k, int) and k >= 0, "k must be integer >= 0")


def _chk_norm(mu: float, sigma: float, *extra: tuple[float, str]) -> None:
    _chk_finite(*extra, (mu, "mu"), (sigma, "sigma"))
    _chk(sigma > 0.0, "sigma must be > 0")


def _chk_exp(lam: float, x: float | None = None) -> None:
    _chk_finite((lam, "lam"))
    _chk(lam > 0.0, "lambda must be > 0")
    if x is not None:
        _chk_finite((x, "x"))
        _chk(x >= 0.0, "x must be >= 0")


def _chk_unif(a: float, b: float, x: float) -> None:
    _chk_finite((a, "a"), (b, "b"), (x, "x"))
    _chk(b > a, "require b > a")


# ---- Binomial ----


def binom_pmf(n: int, p: float, k: int) -> float:
    _chk_binom(n, p, min_n=1)
    _chk(isinstance(k, int) and 0 <= k <= n, "k must be integer in [0,n]")
    return float(_build_frozen("binomial", {"n": n, "p": p}).pmf(k))


def binom_cdf(n: int, p: float, k: int) -> float:
    _chk_binom(n, p, min_n=1)
    _chk(isinstance(k, int) and 0 <= k <= n, "k must be integer in [0,n]")
    return float(_build_frozen("binomial", {"n": n, "p": p}).cdf(k))


def binom_cdf_range(n: int, p: float, kmin: int, kmax: int) -> float:
    _chk(kmin <= kmax, "Require kmin <= kmax")
    return float(binom_cdf(n, p, kmax) - (binom_cdf(n, p, kmin - 1) if kmin > 0 else 0.0))


def binom_atmost(n: int, p: float, k: int) -> float:
    _chk_binom(n, p, min_n=0)
    _chk(isinstance(k, int) and k >= 0, "k must be integer >= 0")
    return float(stats.binom.cdf(k, n, p))


def binom_atleast(n: int, p: float, k: int) -> float:
    _chk_binom(n, p, min_n=0)
    _chk(isinstance(k, int) and k >= 0, "k must be integer >= 0")
    return float(stats.binom.sf(k - 1, n, p)) if k > 0 else 1.0


def binom_between(n: int, p: float, kmin: int, kmax: int) -> float:
    _chk_binom(n, p, min_n=0)
    _chk(isinstance(kmin, int) and kmin >= 0, "kmin must be integer >= 0")
    _chk(isinstance(kmax, int) and kmax >= 0, "kmax must be integer >= 0")
    _chk(kmin <= kmax, "kmin must be <= kmax")
    left = float(stats.binom.cdf(kmax, n, p))
    right = float(stats.binom.cdf(kmin - 1, n, p)) if kmin > 0 else 0.0
    return max(0.0, left - right)


# ---- Poisson ----


def pois_pmf(lam: float, k: int) -> float:
    _chk_pois(lam)
    _chk(isinstance(k, int) and k >= 0, "k must be integer >= 0")
    return float(_build_frozen("poisson", {"lam": lam}).pmf(k))


def pois_cdf(lam: float, k: int) -> float:
    _chk_pois(lam)
    _chk(isinstance(k, int) and k >= 0, "k must be integer >= 0")
    return float(_build_frozen("poisson", {"lam": lam}).cdf(k))


def pois_atleast(lam: float, k: int) -> float:
    _chk_pois(lam)
    _chk(isinstance(k, int) and k >= 0, "k must be integer >= 0")
    return float(_build_frozen("poisson", {"lam": lam}).sf(k - 1)) if k > 0 else 1.0


def pois_between(lam: float, kmin: int, kmax: int) -> float:
    _chk_pois(lam)
    _chk(isinstance(kmin, int) and kmin >= 0, "kmin must be integer >= 0")
    _chk(isinstance(kmax, int) and kmax >= 0, "kmax must be integer >= 0")
    _chk(kmin <= kmax, "kmin must be <= kmax")
    dist = _build_frozen("poisson", {"lam": lam})
    return max(0.0, float(dist.cdf(kmax)) - (float(dist.cdf(kmin - 1)) if kmin > 0 else 0.0))


# ---- Geometric (0-indexed failures before first success) ----


def geom_pmf(p: float, k: int) -> float:
    _chk_geom(p, k)
    return float(_build_frozen("geometric", {"p": p}).pmf(k))


def geom_cdf(p: float, k: int) -> float:
    _chk_geom(p, k)
    return float(_build_frozen("geometric", {"p": p}).cdf(k))


# ---- Normal ----


def norm_pdf(x: float, mu: float, sigma: float) -> float:
    _chk_norm(mu, sigma, (x, "x"))
    return float(_build_frozen("normal", {"mu": mu, "sigma": sigma}).pdf(x))


def norm_cdf(x: float, mu: float, sigma: float) -> float:
    _chk_norm(mu, sigma, (x, "x"))
    return float(_build_frozen("normal", {"mu": mu, "sigma": sigma}).cdf(x))


def norm_interval(lower: float, upper: float, mu: float, sigma: float) -> float:
    _chk_norm(mu, sigma, (lower, "lower"), (upper, "upper"))
    lo, hi = (lower, upper) if lower <= upper else (upper, lower)
    dist = _build_frozen("normal", {"mu": mu, "sigma": sigma})
    return float(dist.cdf(hi) - dist.cdf(lo))


def norm_inv(p: float, mu: float, sigma: float) -> float:
    _chk_norm(mu, sigma, (p, "p"))
    _chk(0.0 < p < 1.0, "p must be in (0,1)")
    return float(_build_frozen("normal", {"mu": mu, "sigma": sigma}).ppf(p))


# ---- Exponential ----


def exp_pdf(lam: float, x: float) -> float:
    _chk_exp(lam, x)
    return float(_build_frozen("exponential", {"lam": lam}).pdf(x))


def exp_cdf(lam: float, x: float) -> float:
    _chk_exp(lam, x)
    return float(_build_frozen("exponential", {"lam": lam}).cdf(x))


def exp_inv(lam: float, p: float) -> float:
    _chk_exp(lam)
    _chk_finite((p, "p"))
    _chk(0.0 < p < 1.0, "p must be in (0,1)")
    return float(-math.log1p(-p) / lam)


# ---- Uniform ----


def unif_pdf(a: float, b: float, x: float) -> float:
    _chk_unif(a, b, x)
    return float(1.0 / (b - a)) if a <= x <= b else 0.0


def unif_cdf(a: float, b: float, x: float) -> float:
    _chk_unif(a, b, x)
    return float(_build_frozen("uniform", {"a": a, "b": b}).cdf(x))


# ---- CLT & Inequalities ----


def clt(mu: float, sigma: float, n: int, lower: float, upper: float) -> float:
    _chk_norm(mu, sigma, (lower, "lower"), (upper, "upper"))
    _chk(isinstance(n, int) and n >= 1, "n must be integer >= 1")
    return norm_interval(lower, upper, mu, sigma / math.sqrt(n))


def markov_bound(mean: float, t: float) -> dict[str, float | bool]:
    _chk_finite((mean, "mean"), (t, "t"))
    _chk(mean >= 0.0, "E[X] must be >= 0 (non-negative random variable)")
    _chk(t > 0.0, "t must be > 0")
    raw = mean / t
    return {"bound": min(1.0, raw), "raw_ratio": raw, "trivial": raw >= 1.0}


def chebyshev_bound(sigma: float, t: float) -> dict[str, float | bool | None]:
    _chk_finite((sigma, "sigma"), (t, "t"))
    _chk(sigma >= 0.0, "sigma must be >= 0")
    _chk(t > 0.0, "t must be > 0")
    raw_outer = (sigma * sigma) / (t * t)
    return {
        "outer_bound": min(1.0, raw_outer),
        "inner_bound": max(0.0, 1.0 - raw_outer),
        "k_sigmas": (t / sigma) if sigma > 0.0 else None,
        "trivial": raw_outer >= 1.0,
    }
