#!/usr/bin/env python3
"""Verify the released frozen comparative tables."""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CE = ROOT / "data" / "comparative_eval"


def read(name):
    with (CE / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    ref = read("reference_14_frozen.csv")
    assert len(ref) == 114
    assert len({r["scope"] for r in ref}) == 14
    assert all(r["scope"] and r["from_state"] and r["trigger"] and r["to_state"] for r in ref)
    assert sum(1 for r in ref if r["scope"] not in {"FLASHMQ-AUTH", "HIVE-RUNTIME", "MQTTNET-BROKER", "RUMQTT-ROUTER", "GOCOAP-OBSERVE", "CYCLONEDDS-FSM"}) == 114

    summary = read("14_scope_summary_primary_frozen14.csv")
    assert len(summary) == 30
    assert {r["scope"] for r in summary} == {r["scope"] for r in ref} | {"ALL"}
    assert {"Ours", "ProtocolGPT"} == {r["method"] for r in summary}

    layer2 = read("mean_layer2_frozen14_fixed.csv")
    assert len(layer2) == 15
    assert {r["scope"] for r in layer2} == {r["scope"] for r in ref} | {"ALL"}
    for r in layer2:
        assert float(r["pg_distinct_guards_mean"]) == 0.0
        assert float(r["pg_distinct_security_checks_mean"]) == 0.0
        assert float(r["pg_distinct_state_effects_mean"]) == 0.0

    digest = hashlib.sha256((CE / "reference_14_frozen.csv").read_bytes()).hexdigest()
    expected = (CE / "reference_14_frozen.sha256").read_text(encoding="utf-8").split()[0]
    assert digest == expected
    print("frozen reference: 114 rows, 14 scopes")
    print("14-scope primary summary: 30 rows")
    print("Layer 2 summary: 15 rows; ProtocolGPT metadata columns are zero")
    print("reference SHA-256:", digest)
    print("PASS")


if __name__ == "__main__":
    main()
