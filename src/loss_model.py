"""
loss_model.py
Monte Carlo loss quantification, VaR/CVaR estimation,
and actuarial insurance policy sizing.
"""

import numpy as np
from dataclasses import dataclass
from typing import List, Dict
from propagation import PropagationResult, AttackParams, ATTACK_VECTORS


@dataclass
class LossScenario:
    """Single Monte Carlo draw."""
    run_id:           int
    blast_radius_pct: float
    base_loss:        float
    variance_loss:    float
    critical_boost:   float
    total_loss:       float


@dataclass
class LossDistribution:
    losses:     np.ndarray     # sorted array of n_runs losses ($M)
    mean:       float
    median:     float
    std:        float
    p50:        float
    p75:        float
    p95:        float          # VaR 95
    p99:        float          # CVaR tail anchor
    max_loss:   float
    n_runs:     int


@dataclass
class InsurancePolicy:
    """
    Actuarial policy sizing output.
    Mirrors the decision logic used in cyber insurance underwriting.
    """
    recommended_limit:    float   # policy tower limit ($M)
    self_insured_retention: float # SIR / deductible ($M)
    risk_transfer_ratio:  float   # % of limit above SIR
    premium_estimate:     float   # rough annual premium ($M), loss-rate proxy
    severity_band:        str     # Low / Moderate / Elevated / Severe


SEVERITY_THRESHOLDS = [
    (5,  "Low"),
    (10, "Moderate"),
    (20, "Elevated"),
    (float("inf"), "Severe"),
]


def _severity(p95: float) -> str:
    for threshold, label in SEVERITY_THRESHOLDS:
        if p95 < threshold:
            return label
    return "Severe"


def run_monte_carlo(
    prop_result: PropagationResult,
    attack_key:  str = "ransomware",
    n_runs:      int = 500,
    seed:        int = None
) -> tuple[List[LossScenario], LossDistribution]:
    """
    Run Monte Carlo loss simulation over n_runs scenarios.

    Each run samples:
      - a randomised blast radius around the observed mean
      - attack-vector base loss and variance
      - a critical-system multiplier if high-value nodes were hit

    Returns
    -------
    scenarios : list of individual LossScenario draws
    dist      : aggregated LossDistribution statistics
    """
    rng    = np.random.default_rng(seed)
    attack = ATTACK_VECTORS[attack_key]

    observed_blast = prop_result.blast_radius_pct / 100
    crit_fraction  = (
        prop_result.n_critical_hit /
        max(1, sum(1 for _ in prop_result.final_states))   # avoid div-zero
    )

    scenarios: List[LossScenario] = []
    raw_losses: List[float] = []

    for i in range(n_runs):
        # randomise blast radius ±40% around observed
        r_blast = observed_blast * (0.6 + rng.random() * 0.8)
        r_blast = min(r_blast, 1.0)

        base      = attack.loss_base  * r_blast
        variance  = attack.loss_var   * r_blast * rng.random()
        crit_lift = crit_fraction * attack.crit_mult * base * (0.5 + rng.random() * 0.5)
        total     = round(base + variance + crit_lift, 3)

        scenarios.append(LossScenario(
            run_id=i,
            blast_radius_pct=round(r_blast * 100, 1),
            base_loss=round(base, 3),
            variance_loss=round(variance, 3),
            critical_boost=round(crit_lift, 3),
            total_loss=total
        ))
        raw_losses.append(total)

    arr = np.array(sorted(raw_losses))

    dist = LossDistribution(
        losses=arr,
        mean=round(float(arr.mean()), 2),
        median=round(float(np.median(arr)), 2),
        std=round(float(arr.std()), 2),
        p50=round(float(np.percentile(arr, 50)), 2),
        p75=round(float(np.percentile(arr, 75)), 2),
        p95=round(float(np.percentile(arr, 95)), 2),
        p99=round(float(np.percentile(arr, 99)), 2),
        max_loss=round(float(arr.max()), 2),
        n_runs=n_runs
    )

    return scenarios, dist


def size_insurance_policy(dist: LossDistribution) -> InsurancePolicy:
    """
    Derive cyber insurance policy parameters from loss distribution.

    Logic:
      - Limit      = P95 × 1.15  (standard 15% claims-cost buffer)
      - Retention  = mean × 0.40 (40% self-insurance of expected loss)
      - Transfer % = (limit - retention) / limit
      - Premium    = limit × loss_rate proxy (0.8–2.5% depending on severity)
    """
    limit     = round(dist.p95 * 1.15, 2)
    retention = round(max(0.5, dist.mean * 0.40), 2)
    transfer  = round((limit - retention) / limit * 100, 1) if limit > 0 else 0.0
    severity  = _severity(dist.p95)

    loss_rate_map = {"Low": 0.008, "Moderate": 0.012, "Elevated": 0.018, "Severe": 0.025}
    premium   = round(limit * loss_rate_map[severity], 3)

    return InsurancePolicy(
        recommended_limit=limit,
        self_insured_retention=retention,
        risk_transfer_ratio=transfer,
        premium_estimate=premium,
        severity_band=severity
    )


def loss_report(dist: LossDistribution, policy: InsurancePolicy) -> str:
    """Human-readable summary for CLI / notebook output."""
    lines = [
        "=" * 52,
        "  CYBER RISK LOSS REPORT",
        "=" * 52,
        f"  Runs simulated       : {dist.n_runs}",
        f"  Mean expected loss   : ${dist.mean}M",
        f"  Median loss (P50)    : ${dist.median}M",
        f"  Std deviation        : ${dist.std}M",
        "",
        "  --- Tail Risk (VaR) ---",
        f"  P75                  : ${dist.p75}M",
        f"  P95 (VaR 95%)        : ${dist.p95}M",
        f"  P99 (CVaR anchor)    : ${dist.p99}M",
        f"  Maximum simulated    : ${dist.max_loss}M",
        "",
        "  --- Insurance Policy Sizing ---",
        f"  Severity band        : {policy.severity_band}",
        f"  Recommended limit    : ${policy.recommended_limit}M",
        f"  Self-insured retain. : ${policy.self_insured_retention}M",
        f"  Risk transfer ratio  : {policy.risk_transfer_ratio}%",
        f"  Est. annual premium  : ${policy.premium_estimate}M",
        "=" * 52,
    ]
    return "\n".join(lines)
