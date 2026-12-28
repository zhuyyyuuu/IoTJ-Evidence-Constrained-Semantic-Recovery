# From Code to Formal Security Analysis: Evidence-Constrained LLM-Assisted Semantic Recovery for IoT Protocol Implementations

**Authors:** Yu Zhu, Siqi Lu, Yong Yu, Qingjun Yuan, and Yongjuan Wang

**Repository:** <https://github.com/zhuyyyuuu/IoTJ-Evidence-Constrained-Semantic-Recovery>

![Framework Overview](docs/framework_overview.png)

This is the public reproduction artifact for the IEEE Internet of Things Journal manuscript **IoT-77543-2026** (Major Revision), *From Code to Formal Security Analysis: Evidence-Constrained LLM-Assisted Semantic Recovery for IoT Protocol Implementations*.

The artifact contains cleaned prompts and JSON Schemas, the E1 three-arm tables, the 28-implementation revision manifest, the frozen 14-scope comparative evaluation data, reproducible statistics and plotting scripts, representative Tamarin theories for F1–F11, cleaned representative runtime tests, and the deterministic ESR toolkit with its MCP server and CLI. It does not redistribute third-party source code or raw execution logs.

## At a glance

- **28 implementations**: 15 MQTT, 8 CoAP, 5 DDS; 9 languages; 4 implementation types.
- **All LLM experiments**: hosted **GLM-5** service alias in a tool-capable CLI harness with a hard maximum of **80 turns**.
- **E1 valid-record yield**: G1 Direct `3,555 / 3,658` (97.2%); G2 Schema `3,665 / 3,764` (97.4%); G3 Ours `4,779 / 4,840` (98.7%); **12,262** assessed records in total.
- **G3 over G2**: **+1,114 valid records (+30.4%)**, with guards `+438` (+41.4%) and effects `+418` (+49.6%) accounting for **76.8%** of the net gain; 22/28 implementations improve, median paired gain **+42.0 records (+28.3%)**.
- **Frozen 14-scope comparative evaluation**: 14 protocol scopes, **114 frozen transition rows**; three-run mean Transition P/R/F1: Ours `0.912 / 0.667 / 0.769` vs. ProtocolGPT `0.912 / 0.646 / 0.756`; mean missed-by-both `25.3`.
- **Layer 2**: on `88.7` matched coarse edges (three-run mean), Ours has `92.3` branch records, `118.3` guards, `34.7` security checks and `128.3` state effects; ProtocolGPT has `81.7` branch records and `0.0 / 0.0 / 0.0` for the three branch-level metadata counts.
- **Behavioral checkpoints**: 7 scenarios, **69** checkpoints: `40 Both`, `22 Ours`, `4 Base.`, `3 None`.
- **Findings**: **11 implementation-level findings (F1–F11)** across **18 affected instances** (8 single-implementation instances plus F2×6, F3×2, F5×2); each is backed by a falsified Tamarin property and runtime reproduction. A public-record audit was checked through **December 23, 2026**. **9** configuration/default observations are summarized separately and are not counted among the 11 findings.
- **Toolkit**: deterministic MCP server and CLI for E1 metrics, source scanning, citation validation, stage-gate checks, IR summaries, and representative Tamarin verification; no LLM calls or credentials are used by the server.

## Repository layout

```text
.
├── README.md
├── LICENSE
├── CITATION.cff
├── pyproject.toml
├── requirements.txt
├── docs/
│   ├── framework_overview.png
│   ├── e1_validation_rates.png
│   └── mcp.md
├── manifest/
│   ├── implementations_28.csv
│   ├── upstream_repositories.csv
│   └── README.md
├── prompts_and_schemas/
│   ├── README.md
│   ├── G1_direct_prompt.txt
│   ├── G2_schema_prompt.txt
│   ├── G3_ours_prompt.md
│   ├── G3_runbook.md
│   ├── G3_stage_schemas.json
│   ├── G3_stage_schemas.md
│   ├── semantic_record.schema.json
│   ├── shared_evidence.schema.json
│   └── ir_rule_contract.schema.json
├── data/
│   ├── README.md
│   ├── E1_28.csv
│   ├── E1_112.csv
│   ├── e1_validation_counts.json
│   ├── closure_gap_audit_28.csv
│   ├── behavior_checkpoints_69.csv
│   └── comparative_eval/
│       ├── README.md
│       ├── reference_14_frozen.csv
│       ├── reference_14_frozen.sha256
│       ├── 14_scope_summary_primary_frozen14.csv
│       └── mean_layer2_frozen14_fixed.csv
├── scripts/
│   ├── README.md
│   ├── compute_e1_stats.py
│   ├── verify_frozen_reference.py
│   └── plot_e1_rates.py
├── src/
│   └── esr_mcp/
│       ├── __init__.py
│       ├── core.py
│       ├── server.py
│       └── cli.py
├── examples/
│   └── flashmq_sample/
├── tests/
│   └── test_mcp_core.py
├── tamarin/
│   ├── README.md
│   ├── check_all.sh
│   ├── mqtt/
│   ├── coap/
│   └── dds/
├── validation_tests/
│   ├── README.md
│   ├── package.json
│   ├── F02_will_acl_bypass.cjs
│   ├── F04_clientid_session_takeover.cjs
│   ├── F07_rpc_response_injection.cjs
│   └── F08_denied_subscribe.cjs
└── RELEASE_MANIFEST.csv
```

## Reproduction

### 1. Recompute all E1 results

The statistics script uses only the Python standard library. It reads the released aggregate tables and checks the paper's values, including the implementation-level cluster bootstrap (`B = 2,000`, `seed = 42`, percentile 95% intervals).

```bash
python scripts/compute_e1_stats.py
```

The script prints `E1 aggregate check: PASS`, the three arm yields and intervals, the G3−G2 delta, category deltas, validation/backtracking counts, and consistency checks.

Optional plot regeneration (requires `matplotlib`):

```bash
python scripts/plot_e1_rates.py
```

### 2. Verify the frozen 14-scope reference

```bash
python scripts/verify_frozen_reference.py
```

The frozen reference CSV preserves all 114 transition rows and their source anchors; its SHA-256 digest is recorded in `data/comparative_eval/reference_14_frozen.sha256`.

### 3. Check the comparative tables

The same command checks the 30-row primary summary and the 15-row Layer 2 summary. `scripts/verify_frozen_reference.py` prints `PASS` when all checks hold.

### 4. Run Tamarin

Tamarin Prover 1.10.0 was used in the paper. Representative theories for F1–F11 are under `tamarin/`; the README maps each finding to its theory and key lemma.

```bash
bash tamarin/check_all.sh
# or one theory:
tamarin-prover --prove tamarin/mqtt/F04_Aedes_ClientID.spthy
```

All selected theories include both safety lemmas and `exists-trace` reachability witnesses. The F2/F10 Comqtt theory is shared by those two finding entries.

### 5. Run representative runtime tests

```bash
cd validation_tests
npm install
node F04_clientid_session_takeover.cjs
MQTT_URL=mqtt://localhost:1883 node F02_will_acl_bypass.cjs
```

See `validation_tests/README.md` for target configurations, preconditions, runtime oracles $\mathcal{O}_\lambda$, and expected observations.

### 6. Use the ESR MCP server and CLI

The previously developed ESR toolkit is included at `src/esr_mcp/`. It provides deterministic operations and a stdio MCP server; it does not call an LLM or read credentials.

```bash
python -m pip install -e .
python -m pytest tests
esr-cli check-e1
esr-cli check-gate examples/flashmq_sample
esr-mcp
```

Set `ESR_ARTIFACT_ROOT` when the server starts outside the repository root. See `docs/mcp.md` for the tool, prompt, and resource list, and for a client configuration example.

## E1 recovery results

| Arm | Valid / assessed | Yield | 95% cluster-bootstrap CI |
|---|---:|---:|---:|
| G1 Direct | 3,555 / 3,658 | 97.2% | 96.24%–98.03% |
| G2 Schema | 3,665 / 3,764 | 97.4% | 95.64%–98.69% |
| G3 Ours | 4,779 / 4,840 | 98.7% | 98.32%–99.11% |

G1 excludes **236** explicitly protocol-irrelevant correct records; **147** untagged correct records are retained (G1 raw totals: 3,791 / 3,894). The single-run E1 protocol uses one final run per implementation per arm; it does not estimate run-to-run variance.

Additional mechanism and consistency facts:

- G3 − G2 = **+1,114** valid records (**+30.4%** relative to G2 valid); category deltas: State `+143`, Message/Event `+115`, Guard `+438`, Effect `+418`.
- Guard and effect gains account for **76.8%** of the net increase.
- G3 outperforms G2 on **22/28** implementations; median paired gain is **+42.0 records / +28.3%**.
- The G3 Validator rejected **194** candidate records; retaining them would reduce the reported yield to **94.9%**.
- Closure-guided backtracking added **433** valid records (**9.1%** of G3 valid yield).
- Pilot **judging-pass consistency** is **130/133** (97.7%). This is not dual-human inter-rater agreement.

## ProtocolGPT comparison and Layer 2

The frozen 114-transition source reference covers 14 protocol scopes; six candidate scopes were excluded before scoring by an outcome-blind inter-pass agreement gate with Jaccard below 0.70. Three independent blind mapping runs were averaged.

| Measure | Ref. | ProtocolGPT | Ours |
|---|---:|---:|---:|
| State | 45 | 43 (95.6%) | 44 (97.8%) |
| Message | 98 | 96 (98.0%) | 97 (99.0%) |
| Transition P/R/F1 | 114 | 0.912 / 0.646 / 0.756 | 0.912 / 0.667 / 0.769 |

Transition F1 SD: ±0.037 (ProtocolGPT) vs. ±0.031 (Ours). Mean missed-by-both: **25.3** reference transitions.

| Layer 2 (three-run mean) | Ours | ProtocolGPT |
|---|---:|---:|
| matched coarse edges | 88.7 | 88.7 |
| branch records | 92.3 | 81.7 |
| distinct guards | 118.3 | 0.0 |
| distinct security checks | 34.7 | 0.0 |
| distinct state effects | 128.3 | 0.0 |

ProtocolGPT's raw transition records do not carry branch-level guard, security-check, or state-effect metadata. The released comparative tables are in `data/comparative_eval/`.

## Behavioral checkpoint comparison

| Protocol | Scenario | Eval. | Both | Ours | Base. | None |
|---|---|---:|---:|---:|---:|---:|
| MQTT | hmq Will | 10 | 3 | 5 | 1 | 1 |
| MQTT | mosquitto takeover | 9 | 7 | 2 | 0 | 0 |
| MQTT | mosquitto Will | 10 | 6 | 3 | 1 | 0 |
| MQTT | FlashMQ retained | 10 | 7 | 2 | 0 | 1 |
| CoAP | libcoap exchange | 10 | 9 | 1 | 0 | 0 |
| DDS | CycloneDDS security | 10 | 5 | 5 | 0 | 0 |
| DDS | Fast-DDS security | 10 | 3 | 4 | 2 | 1 |
| **Total** | | **69** | **40** | **22** | **4** | **3** |

The MQTT baseline is MQTTactic; CoAP baseline is CoAPDialect; DDS baseline is DDS-SecurityVerif. This comparison measures behavioral representation capability, not vulnerability-detection rates. The full 69-checkpoint table is `data/behavior_checkpoints_69.csv`.

## Closure-gap audit

- Initial gaps: **435**.
- Fully resolved with validated source evidence: **381 / 435 (87.6%)**.
- Remaining initial gaps: **21** partially resolved, **26** unresolved in scope, **2** external dependencies, **5** bounded exceptions.
- Backtracking added **6** post-backtracking unresolved gaps; final unresolved set **|V| = 34** (**32 in scope + 2 external**).
- In-scope unresolved count: median **0**, range **0–5**, with **17/28** implementations at zero.
- Partial plus in-scope unresolved: median **1**, range **0–9**, with **13/28** at zero.

The per-implementation table is `data/closure_gap_audit_28.csv`.

## Security findings

The 11 implementation-level findings are:

| Finding | Target(s) | Mechanism |
|---|---|---|
| F1 | Fast-DDS | Pre-authentication participant allocation |
| F2 | comqtt, hmq, moquette, Mochi, HiveMQ CE, VerneMQ | Will authorization bypass |
| F3 | libcoap, aiocoap | Unauthorized CoAP forward-proxy forwarding |
| F4 | Aedes | ClientID exposure and persistent-session control |
| F5 | gmqtt, emqx | Session-expiry limit enforcement inconsistency |
| F6 | moquette | Will processing from an invalid second CONNECT |
| F7 | MQTTnet | Unchecked ResponseTopic/RPC response-channel injection |
| F8 | NanoMQ | Denied SUBSCRIBE does not disconnect |
| F9 | FlashMQ | Denied QoS 2 PUBLISH retains packet identifier |
| F10 | comqtt | Pre-resolution topic-alias ACL bypass |
| F11 | CycloneDDS | GUID-locator binding ignores locator update |

F2 spans six brokers, F3 spans two CoAP implementations, and F5 spans two MQTT 5.0 brokers, giving **18 affected instances** in total. Nine configuration/default observations are summarized in Appendix C and are not counted in the 11 findings. Public advisories, repository records, and prior studies were checked through **December 23, 2026**.

## 28 implementations

The manifest in `manifest/implementations_28.csv` uses the 28 fixed revisions from the paper's implementation table. It lists protocol, implementation, git revision, language, type, LOC, and GitHub stars (checked October 27, 2026). `manifest/upstream_repositories.csv` provides the corresponding upstream repository links for cloning. Third-party source code is not redistributed.

## Prompts and schemas

- **G1 Direct**: a single-pass free-form task over the source tree; no schema or evidence constraints.
- **G2 Schema**: a single-pass task constrained to four semantic record groups; no Scanner, Slicer, Validator, or Coupler.
- **G3 Ours**: a staged pipeline with Scanner, Slicer, Validator, Coupler, closure check, and targeted backtracking; it emits structured IR rule contracts, not `.spthy` files.

The schemas cover semantic records, shared source evidence, and IR rule contracts with `L_rho`, `K_rho`, `A_rho`, `R_rho`, `Pi_rho`, and lemma intents. The G3 prompt is represented by a cleaned English template with Stage 00–14 sections, plus the stage schemas and runbook. The included MCP server exposes these prompts and schemas as server prompts and resources.

## Data and release hygiene

- `data/E1_28.csv`: per-implementation G1/G2/G3 valid and assessed counts.
- `data/E1_112.csv`: 28 implementations × State, Message/Event, Guard, Effect.
- `data/closure_gap_audit_28.csv`: per-implementation closure audit.
- `data/behavior_checkpoints_69.csv`: complete 69-checkpoint table.
- `data/comparative_eval/`: 114-row frozen transition reference, 14-scope primary summary, and Layer 2 summary.

## Citation

```bibtex
@article{zhu2026fromcode,
  title   = {From Code to Formal Security Analysis: Evidence-Constrained LLM-Assisted Semantic Recovery for IoT Protocol Implementations},
  author  = {Zhu, Yu and Lu, Siqi and Yu, Yong and Yuan, Qingjun and Wang, Yongjuan},
  journal = {IEEE Internet of Things Journal},
  year    = {2026},
  note    = {Major revision, manuscript IoT-77543-2026}
}
```

## License

The artifact is released under the MIT License. See `LICENSE`.
