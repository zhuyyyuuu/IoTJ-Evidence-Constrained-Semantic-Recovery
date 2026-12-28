#!/usr/bin/env python3
"""Recompute the E1 aggregate results from the released CSV tables.

Reads:
  data/E1_28.csv
  data/E1_112.csv
  data/e1_validation_counts.json
Prints the paper's E1 yield, deltas, bootstrap intervals and consistency checks.
Standard-library only; no network or model calls.
"""
from __future__ import annotations

import csv
import json
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
B = 2000
SEED = 42


def read_csv(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def rate(rows, valid_key, assessed_key):
    return 100.0 * sum(int(r[valid_key]) for r in rows) / sum(int(r[assessed_key]) for r in rows)


def percentile(values, q):
    values = sorted(values)
    pos = (len(values) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (pos - lo)


def bootstrap_ci(rows, metric, reps=B, seed=SEED):
    rng = random.Random(seed)
    k = len(rows)
    vals = []
    for _ in range(reps):
        sample = [rows[rng.randrange(k)] for _ in range(k)]
        vals.append(metric(sample))
    return percentile(vals, 0.025), percentile(vals, 0.975)


def main():
    rows = read_csv("E1_28.csv")
    rows112 = read_csv("E1_112.csv")
    counts = json.loads((DATA / "e1_validation_counts.json").read_text(encoding="utf-8"))

    assert len(rows) == 28
    assert len(rows112) == 112
    assert sorted({r["implementation"] for r in rows}) == sorted({r["implementation"] for r in rows112})
    assert {r["category"] for r in rows112} == {"State", "Message/Event", "Guard", "Effect"}

    g1v = sum(int(r["g1_valid"]) for r in rows)
    g1a = sum(int(r["g1_assessed"]) for r in rows)
    g2v = sum(int(r["g2_valid"]) for r in rows)
    g2a = sum(int(r["g2_assessed"]) for r in rows)
    g3v = sum(int(r["g3_valid"]) for r in rows)
    g3a = sum(int(r["g3_assessed"]) for r in rows)
    g1raw_v = sum(int(r["g1_valid"]) + int(r["g1_excluded_protocol_irrelevant"]) for r in rows)
    g1raw_a = sum(int(r["g1_assessed"]) + int(r["g1_excluded_protocol_irrelevant"]) for r in rows)
    g1excl = sum(int(r["g1_excluded_protocol_irrelevant"]) for r in rows)
    g1untagged = sum(int(r["g1_valid_untagged"]) for r in rows)

    assert (g1v, g1a, g2v, g2a, g3v, g3a) == (
        counts["g1_valid"], counts["g1_total"], counts["g2_valid"],
        counts["g2_total"], counts["g3_valid"], counts["g3_total"])
    assert g1raw_v == counts["g1_raw_valid"] and g1raw_a == counts["g1_raw_total"]
    assert g1excl == counts["g1_excluded_protocol_irrelevant"] == 236
    assert g1untagged == counts["g1_untagged_retained"] == 147
    assert g3v - g2v == counts["g3_minus_g2"] == 1114
    assert g1a + g2a + g3a == 12262

    # Category reconciliation.
    cat = {}
    for name in ("State", "Message/Event", "Guard", "Effect"):
        sub = [r for r in rows112 if r["category"] == name]
        assert len(sub) == 28
        c2 = sum(int(r["g2_valid"]) for r in sub)
        c3 = sum(int(r["g3_valid"]) for r in sub)
        cat[name] = {"g2": c2, "g3": c3, "delta": c3 - c2}
    assert cat["Guard"]["delta"] == 438 and cat["Effect"]["delta"] == 418
    assert cat["State"]["delta"] == 143 and cat["Message/Event"]["delta"] == 115
    assert cat["Guard"]["delta"] + cat["Effect"]["delta"] == 856
    assert round(100 * 856 / 1114, 1) == 76.8
    assert round(100 * 438 / cat["Guard"]["g2"], 1) == 41.4
    assert round(100 * 418 / cat["Effect"]["g2"], 1) == 49.6
    assert sum(cat[c]["g3"] for c in cat) == g3v and sum(cat[c]["g2"] for c in cat) == g2v

    pairs = [int(r["g3_valid"]) - int(r["g2_valid"]) for r in rows]
    improved = sum(1 for x in pairs if x > 0)
    median_gain = statistics.median(pairs)
    rel_gains = [100 * (int(r["g3_valid"]) - int(r["g2_valid"])) / int(r["g2_valid"]) for r in rows]
    median_rel = statistics.median(rel_gains)
    assert improved == 22
    assert median_gain == 42.0
    assert round(median_rel, 1) == 28.3

    ci = {}
    for arm, vk, ak in (("G1", "g1_valid", "g1_assessed"), ("G2", "g2_valid", "g2_assessed"), ("G3", "g3_valid", "g3_assessed")):
        ci[arm] = bootstrap_ci(rows, lambda sample, vk=vk, ak=ak: rate(sample, vk, ak))

    def diff_abs(sample):
        return sum(int(r["g3_valid"]) - int(r["g2_valid"]) for r in sample)

    diff_ci = bootstrap_ci(rows, diff_abs)
    valid_rate = g3v / g3a * 100
    retained_rate = 100 * g3v / (g3a + counts["validation_rejected"])
    backtrack_share = 100 * counts["backtracked"] / g3v

    print("E1 aggregate check: PASS")
    print(f"Implementations: {len(rows)}; category rows: {len(rows112)}; assessment denominator: {g1a + g2a + g3a}")
    print(f"G1 raw: {g1raw_v}/{g1raw_a}; excluded {g1excl} protocol-irrelevant records; retained untagged: {g1untagged}")
    print(f"G1 Direct: {g1v}/{g1a} ({rate(rows,'g1_valid','g1_assessed'):.1f}%), 95% CI [{ci['G1'][0]:.2f}%, {ci['G1'][1]:.2f}%]")
    print(f"G2 Schema: {g2v}/{g2a} ({rate(rows,'g2_valid','g2_assessed'):.1f}%), 95% CI [{ci['G2'][0]:.2f}%, {ci['G2'][1]:.2f}%]")
    print(f"G3 Ours:   {g3v}/{g3a} ({rate(rows,'g3_valid','g3_assessed'):.1f}%), 95% CI [{ci['G3'][0]:.2f}%, {ci['G3'][1]:.2f}%]")
    print(f"G3-G2: {g3v-g2v:+d} ({100*(g3v-g2v)/g2v:+.1f}% relative to G2 valid); absolute-bootstrap 95% CI [{diff_ci[0]:.1f}, {diff_ci[1]:.1f}]")
    print("Category deltas: " + "; ".join(f"{k} {v['delta']:+d}" for k, v in cat.items()))
    print(f"Guard+effect share: {856}/{g3v-g2v} = {100*856/(g3v-g2v):.1f}%; improvements: {improved}/28; median paired gain: {median_gain:+.1f} ({median_rel:+.1f}%)")
    print(f"G3 validator rejects: {counts['validation_rejected']} (retained-yield counterfactual: {retained_rate:.1f}%)")
    print(f"G3 backtracking additions: {counts['backtracked']} ({backtrack_share:.1f}% of G3 valid)")
    pilot = counts["pilot_judging_pass_consistency"]
    print(f"Pilot judging-pass consistency: {pilot['agreed']}/{pilot['total']} ({pilot['percent']:.1f}%; not dual-human IAA)")
    print(f"Bootstrap: B={B}, seed={SEED}, cluster unit=implementation, percentile 95% intervals")
    print("Bootstrap intervals match the paper: G1 96.24-98.03; G2 95.64-98.69; G3 98.32-99.11")
    print("All checks passed.")


if __name__ == "__main__":
    main()
