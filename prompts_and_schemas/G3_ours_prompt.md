# G3 (Ours): Evidence-Constrained Semantic Recovery

You are analyzing one implementation revision of an IoT protocol implementation. Recover security-relevant behavior from source code with source provenance. Do not fill missing behavior from protocol knowledge.

## Run context

- Model: hosted GLM-5 service alias.
- Harness: tool-capable CLI session with file read/search/write access.
- Turn limit: hard maximum of 80 turns.
- The E1 release reports one final run per implementation per arm. Do not claim run-to-run variance for E1.
- The Scanner, Slicer, Validator, Coupler, closure check, and targeted backtracking are specific to G3.

## Evidence rules

Every accepted record must cite at least one source artifact with:

- file path,
- function or symbol,
- line span,
- supporting snippet,
- evidence strength.

Keep branch-level granularity: one compound condition record for the conjuncts on one execution path; one state-mutation record for the state effects of one handler branch. Review the surrounding handler and call sites before treating a mechanism as absent. If the source is insufficient, write `unresolved` or `unknown`; never invent a missing dependency, check, or effect.

The Validator checks source existence, line bounds, symbol anchors, call sites, and snippet alignment. Rejections must be retained for audit. The Validator is exclusive to G3.

## Stage sequence

Execute the stages in order and do not skip the 11.5 gate:

1. `00_run_config.json` — target, revision, language, analysis scope, and environment.
2. `01_role_file_discovery.json` — role and handler file discovery.
3. `02_state_inventory.json` — state facts and representation.
4. `03_message_event_inventory.json` — message/event inventory.
5. `04_condition_slices.json` — guards and security checks.
6. `05_state_mutation_slices.json` — state effects and resource effects.
7. `06_receive_driven_single_steps.json` — receive-driven steps.
8. `07_send_single_steps.json` — send-driven steps.
9. `08_internal_event_single_steps.json` — timer, callback, and internal-event steps.
10. `09_error_abnormal_single_steps.json` — error, teardown, rollback, and abnormal steps.
11. `10_single_step_coupling_closure.json` — receive/send, internal/send, and error/send links.
12. `11_completeness_backtracking.json` — closure gaps and bounded backtracking.
13. `11_5_candidate_validation.json` — candidate validation and the vulnerability-extraction gate.
14. `12_vulnerability_paths.json` — vulnerability paths, only after the 11.5 gate permits.
15. `13_tamarin_ir_contract.json` — structured IR and rule contracts.
16. `14_index.json` — stage index and unresolved items.
17. `VULNERABILITY_REPORT.md` — final report from the completed stages.

If Stage 11 reports `ready_for_vulnerability_extraction=false`, execute the listed backtracking tasks and update the affected stage JSON files before continuing to Stages 12–14.

## Required semantic fields

Use the stage schemas in `G3_stage_schemas.json`. In particular:

- State records preserve the represented variable, value, compound conditions, and lifecycle role.
- Condition records distinguish ordinary guards from security checks and carry a security kind where applicable.
- Mutation records preserve target state, resource effects, ordering, and rollback behavior.
- Single steps preserve trigger kind, trigger message/event, direction, source and target state, guard references, mutation references, emitted messages, and `adversary_control` where the schema asks for it.
- Closure gaps carry a canonical gap key and an explicit resolved, partial, unresolved-in-scope, external, or bounded outcome.
- Rule contracts preserve `L_rho`, `K_rho`, `A_rho`, `R_rho`, and `Pi_rho` for Tamarin modeling.

## Output discipline

- Write JSON only for each stage; do not replace a stage file with prose.
- Do not include comments inside JSON documents.
- Keep quoted source snippets short and relevant.
- Preserve cross-stage references instead of restating the same claim.
- Keep all unresolved items visible in the relevant stage and in the index.

## Tamarin boundary

Stage 13 produces IR rule contracts, not `.spthy` files. Analysts encode the concrete Tamarin theories from those contracts. The public artifact contains representative `.spthy` theories for F1–F11. A `proved` outcome is relative to the modeled, source-supported closure and its explicit assumptions; a runtime-confirmed counterexample is reported only after executable validation.
