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

Stage 00 — Configure the run
- Set the target, revision, protocol, language, analysis scope, and environment.
- Write `00_run_config.json` using the stage schema.

Stage 01 — Discover roles and files
- Identify handler files, entry points, callback surfaces, and supporting modules.
- Write `01_role_file_discovery.json`.

Stage 02 — Recover the state inventory
- Recover represented variables, values, compound conditions, lifecycle roles, and definitions.
- Write `02_state_inventory.json`.

Stage 03 — Recover messages and events
- Recover incoming, outgoing, internal, timer, and error events.
- Write `03_message_event_inventory.json`.

Stage 04 — Recover conditions and security checks
- Split guards by execution branch and mark security gates and their properties.
- Write `04_condition_slices.json`.

Stage 05 — Recover state mutations and effects
- Preserve target variable, old value, new value, ordering, rollback, and resource effects.
- Write `05_state_mutation_slices.json`.

Stage 06 — Recover receive-driven steps
- Reconstruct receive-triggered steps, condition references, mutation references, and sends.
- Write `06_receive_driven_single_steps.json`.

Stage 07 — Recover send-driven steps
- Reconstruct send-triggered steps and message construction.
- Write `07_send_single_steps.json`.

Stage 08 — Recover internal-event steps
- Reconstruct timer, callback, queue, and internal-event steps.
- Write `08_internal_event_single_steps.json`.

Stage 09 — Recover error and abnormal steps
- Reconstruct error, teardown, rollback, timeout, and residual-state behavior.
- Write `09_error_abnormal_single_steps.json`.

Stage 10 — Couple single steps
- Link receive/send, internal/send, and error/send families; record orphan and injectable receives.
- Write `10_single_step_coupling_closure.json`.

Stage 11 — Audit closure gaps and backtrack
- Identify canonical closure gaps, classify their status, and execute bounded source backtracking when required.
- Write `11_completeness_backtracking.json`.

Stage 11.5 — Validate candidates and gate extraction
- Validate candidate records and set `ready_for_vulnerability_extraction`.
- Write `11_5_candidate_validation.json`.
- If the gate is false, execute the listed backtracking work and update the affected stage files before continuing.

Stage 12 — Build vulnerability paths
- Build candidate paths only when Stage 11.5 permits extraction.
- Write `12_vulnerability_paths.json`.

Stage 13 — Build the Tamarin IR and rule contracts
- Encode `L_rho`, `K_rho`, `A_rho`, `R_rho`, and `Pi_rho` in structured rule contracts and lemma intents.
- Write `13_tamarin_ir_contract.json`.

Stage 14 — Index the result
- Index all stage files, decisions, rejected records, and unresolved items.
- Write `14_index.json` and the final report file.
