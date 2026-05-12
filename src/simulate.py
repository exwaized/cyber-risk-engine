"""
simulate.py
CLI entry point — run a full simulation and print results.

Usage:
    python simulate.py
    python simulate.py --attack zero_day --nodes 60 --density 4 --patch 0.3 --seg 1
"""

import argparse
import random
from network      import build_network, NetworkConfig, network_summary
from propagation  import run_propagation, ATTACK_VECTORS
from loss_model   import run_monte_carlo, size_insurance_policy, loss_report


def parse_args():
    p = argparse.ArgumentParser(description="Cyber Risk Propagation Engine")
    p.add_argument("--attack",  default="ransomware",
                   choices=list(ATTACK_VECTORS.keys()),
                   help="Attack vector")
    p.add_argument("--nodes",   type=int,   default=40,   help="Number of network nodes")
    p.add_argument("--density", type=int,   default=3,    help="Connectivity density 1–5")
    p.add_argument("--patch",   type=float, default=0.40, help="Patch coverage 0–1")
    p.add_argument("--seg",     type=int,   default=1,    help="Segmentation level 0–3")
    p.add_argument("--seed",    type=int,   default=None, help="Random seed")
    p.add_argument("--runs",    type=int,   default=500,  help="Monte Carlo runs")
    return p.parse_args()


def main():
    args = parse_args()

    cfg = NetworkConfig(
        n_nodes=args.nodes,
        density=args.density,
        patch_coverage=args.patch,
        segmentation=args.seg,
        seed=args.seed
    )

    print(f"\n{'='*52}")
    print(f"  Cyber Risk Propagation Engine")
    print(f"{'='*52}")
    print(f"  Attack vector  : {ATTACK_VECTORS[args.attack].name}")
    print(f"  Network nodes  : {cfg.n_nodes}")
    print(f"  Density        : {cfg.density}/5")
    print(f"  Patch coverage : {cfg.patch_coverage*100:.0f}%")
    print(f"  Segmentation   : {cfg.segmentation}/3")
    print()

    # 1. Build network
    nodes, G = build_network(cfg)
    summary  = network_summary(nodes, G)
    print(f"  Network built  : {summary['n_nodes']} nodes, "
          f"{summary['n_edges']} edges, "
          f"avg degree {summary['avg_degree']}")
    print(f"  Critical nodes : {summary['n_critical']}")
    print(f"  Connected      : {summary['is_connected']}")
    print()

    # 2. Propagation
    rng    = random.Random(args.seed)
    result = run_propagation(nodes, G, cfg, attack_key=args.attack,
                             max_ticks=30, rng=rng)

    print(f"  Breach contained in {result.total_ticks} ticks")
    print(f"  Nodes compromised  : {result.n_compromised} / {cfg.n_nodes} "
          f"({result.blast_radius_pct}%)")
    print(f"  Critical nodes hit : {result.n_critical_hit}")
    print(f"  Est. containment   : {result.ttc_estimate_hrs:.0f} hrs")
    print()

    # 3. Monte Carlo + insurance
    _, dist  = run_monte_carlo(result, attack_key=args.attack,
                               n_runs=args.runs, seed=args.seed)
    policy   = size_insurance_policy(dist)

    print(loss_report(dist, policy))


if __name__ == "__main__":
    main()
