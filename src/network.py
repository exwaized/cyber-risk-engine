"""
network.py
Enterprise network graph construction and topology management.
"""

import numpy as np
import networkx as nx
import random
from dataclasses import dataclass, field
from typing import List, Dict, Tuple
from enum import Enum


class NodeState(Enum):
    HEALTHY     = "healthy"
    EXPOSED     = "exposed"
    COMPROMISED = "compromised"
    PATCHED     = "patched"
    ISOLATED    = "isolated"


class NodeTier(Enum):
    DMZ         = 0   # Edge / perimeter
    APP         = 1   # Application servers
    CORE        = 2   # DB / core systems (critical)
    IAM         = 3   # Identity / auth (critical)
    ENDPOINT    = 4   # User endpoints


CRITICAL_TIERS = {NodeTier.CORE, NodeTier.IAM}

TIER_DISTRIBUTION = [0.15, 0.20, 0.20, 0.15, 0.30]  # fraction of nodes per tier


@dataclass
class Node:
    id:       int
    tier:     NodeTier
    state:    NodeState = NodeState.HEALTHY
    patched:  bool      = False
    critical: bool      = False

    def is_active(self) -> bool:
        """Node can still be infected."""
        return self.state in (NodeState.HEALTHY, NodeState.EXPOSED)


@dataclass
class NetworkConfig:
    n_nodes:        int   = 40
    density:        int   = 3      # 1–5
    patch_coverage: float = 0.40   # 0–1
    segmentation:   int   = 1      # 0–3
    seed:           int   = None


SEG_CROSS_ZONE_MULTIPLIER = [1.0, 0.75, 0.45, 0.15]  # indexed by segmentation level
DENSITY_MULTIPLIER        = [1.2, 1.6, 2.2, 3.0, 4.2]


def build_network(cfg: NetworkConfig) -> Tuple[List[Node], nx.Graph]:
    """
    Build enterprise network topology.

    Returns:
        nodes : list of Node objects
        G     : NetworkX graph (edges carry no weight; topology only)
    """
    rng = random.Random(cfg.seed)
    np.random.seed(cfg.seed)

    n = cfg.n_nodes
    nodes: List[Node] = []

    # --- assign tiers ---
    tier_counts = [max(1, round(f * n)) for f in TIER_DISTRIBUTION]
    tier_counts[-1] = n - sum(tier_counts[:-1])  # absorb rounding remainder

    tier_list: List[NodeTier] = []
    for tier, count in zip(NodeTier, tier_counts):
        tier_list.extend([tier] * count)
    rng.shuffle(tier_list)

    for i, tier in enumerate(tier_list):
        patched  = rng.random() < cfg.patch_coverage
        critical = tier in CRITICAL_TIERS
        nodes.append(Node(id=i, tier=tier, patched=patched, critical=critical,
                          state=NodeState.PATCHED if patched else NodeState.HEALTHY))

    # --- build edges (k-nearest neighbors per node, density-controlled) ---
    coords = np.column_stack([
        np.random.uniform(0, 100, n),
        np.random.uniform(0, 100, n)
    ])

    G = nx.Graph()
    G.add_nodes_from(range(n))

    k_base = DENSITY_MULTIPLIER[min(cfg.density - 1, 4)]
    for i in range(n):
        dists = np.linalg.norm(coords - coords[i], axis=1)
        dists[i] = np.inf
        k = max(1, round((1 + rng.random() * 2) * k_base))
        neighbors = np.argsort(dists)[:k]
        for j in neighbors:
            if not G.has_edge(i, int(j)):
                G.add_edge(i, int(j))

    # --- seed initial compromise (1–2 nodes, preferring DMZ) ---
    dmz_nodes = [nd.id for nd in nodes if nd.tier == NodeTier.DMZ and not nd.patched]
    seed_pool  = dmz_nodes if dmz_nodes else [nd.id for nd in nodes if not nd.patched]
    n_seeds    = min(2, len(seed_pool))
    for idx in rng.sample(seed_pool, n_seeds):
        nodes[idx].state = NodeState.COMPROMISED

    return nodes, G


def get_adjacency(G: nx.Graph, node_id: int) -> List[int]:
    return list(G.neighbors(node_id))


def network_summary(nodes: List[Node], G: nx.Graph) -> Dict:
    state_counts = {}
    for s in NodeState:
        state_counts[s.value] = sum(1 for nd in nodes if nd.state == s)

    return {
        "n_nodes":          len(nodes),
        "n_edges":          G.number_of_edges(),
        "avg_degree":       round(sum(dict(G.degree()).values()) / len(nodes), 2),
        "n_critical":       sum(1 for nd in nodes if nd.critical),
        "state_counts":     state_counts,
        "is_connected":     nx.is_connected(G),
    }
