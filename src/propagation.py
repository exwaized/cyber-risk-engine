"""
propagation.py
Stochastic breach propagation using the Independent Cascade model
with attack-vector calibration and segmentation controls.
"""

import random
from dataclasses import dataclass
from typing import List, Dict, Tuple
from network import Node, NodeState, NodeTier, NetworkConfig, get_adjacency, SEG_CROSS_ZONE_MULTIPLIER
import networkx as nx


# ---------------------------------------------------------------------------
# Attack vector parameters
# Calibrated against: Verizon DBIR 2023, IBM Cost of Data Breach 2023
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AttackParams:
    name:         str
    spread_rate:  float   # base per-neighbor infection probability
    loss_base:    float   # mean loss base ($M)
    loss_var:     float   # loss variance ($M)
    ttc_hours:    int     # baseline time-to-containment (hours)
    crit_mult:    float   # loss multiplier when critical nodes hit
    patch_bypass: float   # fraction of patch effectiveness bypassed (0–1)


ATTACK_VECTORS: Dict[str, AttackParams] = {
    "ransomware": AttackParams(
        name="Ransomware", spread_rate=0.42, loss_base=8,  loss_var=14,
        ttc_hours=72,  crit_mult=1.8, patch_bypass=0.08
    ),
    "supply_chain": AttackParams(
        name="Supply chain compromise", spread_rate=0.35, loss_base=12, loss_var=22,
        ttc_hours=120, crit_mult=2.2, patch_bypass=0.55
    ),
    "phishing": AttackParams(
        name="Phishing / credential theft", spread_rate=0.28, loss_base=3,  loss_var=8,
        ttc_hours=48,  crit_mult=1.2, patch_bypass=0.10
    ),
    "zero_day": AttackParams(
        name="Zero-day exploit", spread_rate=0.55, loss_base=15, loss_var=30,
        ttc_hours=96,  crit_mult=2.5, patch_bypass=0.90
    ),
    "insider": AttackParams(
        name="Insider threat", spread_rate=0.22, loss_base=5,  loss_var=12,
        ttc_hours=168, crit_mult=1.6, patch_bypass=0.70
    ),
}


@dataclass
class PropagationStep:
    tick:         int
    newly_exposed:     List[int]
    newly_compromised: List[int]
    newly_isolated:    List[int]
    state_snapshot:    Dict[str, int]   # state → count


@dataclass
class PropagationResult:
    steps:            List[PropagationStep]
    final_states:     Dict[int, NodeState]
    n_compromised:    int
    n_critical_hit:   int
    blast_radius_pct: float
    ttc_estimate_hrs: float
    total_ticks:      int


def _same_zone(a: Node, b: Node) -> bool:
    return abs(a.tier.value - b.tier.value) <= 1


def _infect_probability(
    node: Node,
    compromised_neighbors: List[Node],
    attack: AttackParams,
    seg_level: int
) -> float:
    """
    Independent cascade: each compromised neighbor is an independent
    infection trial. Compound across neighbors, apply segmentation penalty
    for cross-zone spread.
    """
    if not compromised_neighbors:
        return 0.0

    seg_mult = SEG_CROSS_ZONE_MULTIPLIER[min(seg_level, 3)]

    prob_no_infect = 1.0
    for nbr in compromised_neighbors:
        zone_factor = 1.0 if _same_zone(node, nbr) else seg_mult
        p = attack.spread_rate * zone_factor

        if node.patched:
            p *= attack.patch_bypass

        prob_no_infect *= (1 - p)

    return 1 - prob_no_infect


def run_propagation(
    nodes: List[Node],
    G: nx.Graph,
    cfg: NetworkConfig,
    attack_key: str = "ransomware",
    max_ticks: int = 30,
    ir_isolation_rate: float = 0.12,
    rng: random.Random = None
) -> PropagationResult:
    """
    Run full breach propagation simulation.

    Parameters
    ----------
    nodes            : list of Node objects (mutated in-place)
    G                : NetworkX graph
    cfg              : NetworkConfig (used for segmentation)
    attack_key       : key into ATTACK_VECTORS
    max_ticks        : hard stop on simulation steps
    ir_isolation_rate: probability per tick that an exposed node is isolated by IR
    rng              : optional seeded Random for reproducibility

    Returns
    -------
    PropagationResult with full step history and final metrics
    """
    if rng is None:
        rng = random.Random()

    attack  = ATTACK_VECTORS[attack_key]
    steps   = []
    n_total = len(nodes)

    for tick in range(max_ticks):
        new_exposed     = []
        new_compromised = []
        new_isolated    = []
        pending         = {}   # node_id → new state

        for nd in nodes:
            if not nd.is_active():
                continue

            nbrs = get_adjacency(G, nd.id)
            comp_nbrs = [nodes[j] for j in nbrs if nodes[j].state == NodeState.COMPROMISED]

            # --- infection attempt ---
            p = _infect_probability(nd, comp_nbrs, attack, cfg.segmentation)
            if p > 0 and rng.random() < p:
                if nd.state == NodeState.EXPOSED:
                    pending[nd.id] = NodeState.COMPROMISED
                else:
                    pending[nd.id] = NodeState.EXPOSED

            # --- IR isolation: exposed nodes get isolated before full compromise ---
            if nd.state == NodeState.EXPOSED and nd.id not in pending:
                if rng.random() < ir_isolation_rate:
                    pending[nd.id] = NodeState.ISOLATED

        # apply all pending state changes
        for nid, new_state in pending.items():
            nodes[nid].state = new_state
            if new_state == NodeState.EXPOSED:
                new_exposed.append(nid)
            elif new_state == NodeState.COMPROMISED:
                new_compromised.append(nid)
            elif new_state == NodeState.ISOLATED:
                new_isolated.append(nid)

        state_snapshot = {}
        for s in NodeState:
            state_snapshot[s.value] = sum(1 for nd in nodes if nd.state == s)

        steps.append(PropagationStep(
            tick=tick,
            newly_exposed=new_exposed,
            newly_compromised=new_compromised,
            newly_isolated=new_isolated,
            state_snapshot=state_snapshot
        ))

        if not new_exposed and not new_compromised:
            break   # breach contained

    # --- final metrics ---
    final_states  = {nd.id: nd.state for nd in nodes}
    n_comp        = sum(1 for nd in nodes if nd.state == NodeState.COMPROMISED)
    n_crit_hit    = sum(1 for nd in nodes if nd.critical and nd.state == NodeState.COMPROMISED)
    blast_pct     = n_comp / n_total * 100
    ttc_est       = attack.ttc_hours * (1 + blast_pct / 200)

    return PropagationResult(
        steps=steps,
        final_states=final_states,
        n_compromised=n_comp,
        n_critical_hit=n_crit_hit,
        blast_radius_pct=round(blast_pct, 1),
        ttc_estimate_hrs=round(ttc_est, 0),
        total_ticks=len(steps)
    )
