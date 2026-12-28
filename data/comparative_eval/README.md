# Frozen 14-scope comparative evaluation

This comparative evaluation uses a frozen source-only transition reference for 14 protocol scopes. Each scope was evaluated with three independent blind mapping runs; the reported P/R/F1 values are arithmetic means of the three runs, with population SD across runs.

## Files

- `reference_14_frozen.csv` — 114 frozen transition rows across 14 scopes.
- `14_scope_summary_primary_frozen14.csv` — per-scope primary P/R/F1 mean and SD.
- `mean_layer2_frozen14_fixed.csv` — per-scope matched-edge and branch-level Layer 2 statistics, three-run mean.

## Scope and exclusion rule

The reference covers 14 scopes. Six further candidate scopes were excluded before scoring by an outcome-blind inter-pass agreement gate with state-pair Jaccard below 0.70. The excluded scopes do not appear in the comparative tables:

`FLASHMQ-AUTH`, `HIVE-RUNTIME`, `MQTTNET-BROKER`, `RUMQTT-ROUTER`, `GOCOAP-OBSERVE`, `CYCLONEDDS-FSM`.

The reference has 114 transition rows across the 14 scopes. All rows retain their source anchors and transition keys.

## Frozen-reference provenance

`reference_14_frozen.csv` preserves all 114 consensus transition rows, state endpoints, canonical triggers, source anchors, evidence notes, and dual-pass support across the 14 admitted scopes. Its SHA-256 digest is recorded in `reference_14_frozen.sha256`:

`5584dbe3616f2120aa4f0f424f95e6c0a0e9581b097547a52970df31579ec8ff`

## Metric definitions

- **Primary**: candidate records in the declared primary state space with fully resolved from-state, trigger, and to-state. This is the main table.
- **Sensitivity**: all in-scope candidate records contribute to the predicted denominator; non-primary and incomplete primary records count as false positives.
- **Conservative**: primary-state-space records with unresolved fields count as false positives; non-primary records are excluded.
- **Layer 2**: on matched coarse reference edges, branch records and distinct guard, security-check, and state-effect counts. ProtocolGPT's raw transition schema contains no branch-level guard, security-check, or state-effect metadata; its three metadata columns are 0.0.

The six-scope exclusion rule and the Layer 2 definitions are independent of the P/R/F1 outcome.
