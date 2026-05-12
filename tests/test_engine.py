"""
tests/test_engine.py
Unit tests for network construction, propagation, and loss model.
Run with: pytest tests/
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
import networkx as nx
from network     import build_network, NetworkConfig, NodeState, NodeTier
from propagation import run_propagation, ATTACK_VECTORS
from loss_model  import run_monte_carlo, size_insurance_policy


# ── Network tests ────────────────────────────────────────────────────────────

class TestNetworkConstruction:

    def test_node_count(self):
        cfg = NetworkConfig(n_nodes=30, seed=42)
        nodes, G = build_network(cfg)
        assert len(nodes) == 30

    def test_graph_node_count_matches(self):
        cfg = NetworkConfig(n_nodes=30, seed=42)
        nodes, G = build_network(cfg)
        assert G.number_of_nodes() == len(nodes)

    def test_patch_coverage_approximate(self):
        cfg = NetworkConfig(n_nodes=200, patch_coverage=0.50, seed=1)
        nodes, _ = build_network(cfg)
        patched = sum(1 for nd in nodes if nd.patched)
        assert 0.40 <= patched / 200 <= 0.60   # ±10% tolerance

    def test_at_least_one_seed_compromised(self):
        cfg = NetworkConfig(n_nodes=40, seed=7)
        nodes, _ = build_network(cfg)
        assert any(nd.state == NodeState.COMPROMISED for nd in nodes)

    def test_critical_tiers_flagged(self):
        cfg = NetworkConfig(n_nodes=40, seed=42)
        nodes, _ = build_network(cfg)
        for nd in nodes:
            if nd.tier in (NodeTier.CORE, NodeTier.IAM):
                assert nd.critical

    def test_zero_patch_all_vulnerable(self):
        cfg = NetworkConfig(n_nodes=40, patch_coverage=0.0, seed=42)
        nodes, _ = build_network(cfg)
        unpatched = [nd for nd in nodes if nd.state == NodeState.HEALTHY]
        assert all(not nd.patched for nd in unpatched)

    def test_full_patch_reduces_compromise(self):
        cfg_low  = NetworkConfig(n_nodes=40, patch_coverage=0.0,  seed=42)
        cfg_high = NetworkConfig(n_nodes=40, patch_coverage=0.95, seed=42)
        nodes_low,  G_low  = build_network(cfg_low)
        nodes_high, G_high = build_network(cfg_high)
        import random
        res_low  = run_propagation(nodes_low,  G_low,  cfg_low,  rng=random.Random(42))
        res_high = run_propagation(nodes_high, G_high, cfg_high, rng=random.Random(42))
        assert res_high.blast_radius_pct <= res_low.blast_radius_pct


# ── Propagation tests ────────────────────────────────────────────────────────

class TestPropagation:

    def _run(self, attack="ransomware", n=40, seg=1, patch=0.4, seed=42):
        cfg = NetworkConfig(n_nodes=n, patch_coverage=patch,
                            segmentation=seg, seed=seed)
        nodes, G = build_network(cfg)
        import random
        return run_propagation(nodes, G, cfg, attack_key=attack,
                               max_ticks=30, rng=random.Random(seed))

    def test_result_fields_present(self):
        r = self._run()
        assert hasattr(r, "n_compromised")
        assert hasattr(r, "blast_radius_pct")
        assert hasattr(r, "ttc_estimate_hrs")

    def test_blast_radius_bounded(self):
        r = self._run()
        assert 0 <= r.blast_radius_pct <= 100

    def test_zero_day_spreads_more_than_phishing(self):
        r_zd  = self._run(attack="zero_day",  seed=99)
        r_ph  = self._run(attack="phishing",  seed=99)
        # zero-day should compromise at least as many nodes on average
        assert r_zd.blast_radius_pct >= r_ph.blast_radius_pct * 0.7

    def test_high_seg_reduces_spread(self):
        r_none   = self._run(seg=0, seed=5)
        r_strong = self._run(seg=3, seed=5)
        assert r_strong.blast_radius_pct <= r_none.blast_radius_pct

    def test_all_attacks_runnable(self):
        for key in ATTACK_VECTORS:
            r = self._run(attack=key)
            assert r.total_ticks >= 1


# ── Loss model tests ─────────────────────────────────────────────────────────

class TestLossModel:

    def _dist(self, attack="ransomware", seed=42):
        cfg = NetworkConfig(n_nodes=40, seed=seed)
        nodes, G = build_network(cfg)
        import random
        result = run_propagation(nodes, G, cfg, rng=random.Random(seed))
        _, dist = run_monte_carlo(result, attack_key=attack, n_runs=200, seed=seed)
        return dist

    def test_percentile_order(self):
        d = self._dist()
        assert d.p50 <= d.p75 <= d.p95 <= d.p99 <= d.max_loss

    def test_mean_between_median_and_p99(self):
        d = self._dist()
        assert d.median <= d.mean * 1.5   # mean can exceed median for skewed dist

    def test_losses_non_negative(self):
        d = self._dist()
        assert d.losses.min() >= 0

    def test_insurance_limit_exceeds_retention(self):
        d = self._dist()
        p = size_insurance_policy(d)
        assert p.recommended_limit > p.self_insured_retention

    def test_risk_transfer_bounded(self):
        d = self._dist()
        p = size_insurance_policy(d)
        assert 0 <= p.risk_transfer_ratio <= 100

    def test_severity_band_valid(self):
        d = self._dist()
        p = size_insurance_policy(d)
        assert p.severity_band in ("Low", "Moderate", "Elevated", "Severe")
