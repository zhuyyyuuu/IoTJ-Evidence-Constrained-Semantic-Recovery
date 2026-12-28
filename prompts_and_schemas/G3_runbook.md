# G3 execution runbook (Stages 00–14 + 11.5)

This runbook accompanies `G3_pipeline_prompt.md`. Read the full pipeline prompt before starting. The prompt is authoritative for every field, enum, and transition condition; this file only records execution discipline and output locations.

## Output directory

- Create a fresh output directory for each run, under the selected agent workspace, e.g. `analysis_output/`.
- Never overwrite a previous run; use `analysis_output2/`, `analysis_output3/`, etc.
- Write JSON only for each stage; do not substitute prose for a stage file.
- The pipeline does **not** directly generate `.spthy` files. Stage 13 produces the Tamarin IR / rule contracts. Representative `.spthy` theories are in `../tamarin/`.

## Stage order and output files

Execute in this order and only after the previous stage has passed its check:

1. Stage 00 → `analysis_output/00_run_config.json`
2. Stage 01 → `analysis_output/01_role_file_discovery.json`
3. Stage 02 → `analysis_output/02_state_inventory.json`
4. Stage 03 → `analysis_output/03_message_event_inventory.json`
5. Stage 04 → `analysis_output/04_condition_slices.json`
6. Stage 05 → `analysis_output/05_state_mutation_slices.json`
7. Stage 06 → `analysis_output/06_receive_driven_single_steps.json`
8. Stage 07 → `analysis_output/07_send_single_steps.json`
9. Stage 08 → `analysis_output/08_internal_event_single_steps.json`
10. Stage 09 → `analysis_output/09_error_abnormal_single_steps.json`
11. Stage 10 → `analysis_output/10_single_step_coupling_closure.json`
12. Stage 11 → `analysis_output/11_completeness_backtracking.json`
13. Stage 11.5 → `analysis_output/11_5_candidate_validation.json`
14. Stage 12 → `analysis_output/12_vulnerability_paths.json`
15. Stage 13 → `analysis_output/13_tamarin_ir_contract.json`
16. Stage 14 → `analysis_output/index.json`
17. Final report → `VULNERABILITY_REPORT.md`

Follow the stop/gate conditions in the pipeline prompt. In particular, if Stage 11 reports `ready_for_vulnerability_extraction=false`, do not run Stages 12–14 until the listed backtracking tasks have been executed and the affected stage JSON files have been extended.

## Execution discipline

- No parallel stages and no skipping. Finish the current stage before starting the next.
- Read the preceding stage JSONs; do not invent missing entities from protocol knowledge.
- Every record that asserts behavior must carry source evidence with file, function, symbol, line range, snippet, and evidence strength.
- If the source is insufficient, record `unknown` or an unresolved item rather than filling the gap from memory.
- Do not include comments or prose inside the stage JSON files.
- Do not treat a mitigated candidate as a confirmed vulnerability; the stage prompt defines `confirmed`, `mitigated`, `unconfirmed`, and `needs_backtracking`.
- Preserve source provenance; later stage records should reference earlier synthetic IDs (state, message/event, condition, mutation, step, candidate) rather than silently restating them.
- Read the relevant source files; do not build a record from a fragment when the surrounding handler, condition, or call site is needed to establish the claim. Keep evidence strength explicit.

## High-risk path focus

- For every QoS > 0 path, separate PUBLISH, PUBREC, PUBREL, and PUBCOMP for QoS 2 and check whether ACL/authorization is applied at each stage.
- For Topic Alias handling, record the order of alias resolution and ACL checking.
- For Will messages, check both the CONNECT storage point and the DISCONNECT/publish point for authorization, not only one of them.
- For session takeover, check whether the transferred subscriptions are re-authorized after the takeover.
- Keep these checks tied to the schema fields (`security_tags`, `suspicion_tags`, ordering fields, and evidence references) rather than adding prose outside the JSON.

## Suggested stage checks

The original E1 runs used the following checks before moving on. They are sanity checks, not a substitute for the stage instructions:

| Stage | Check |
|---|---|
| 00 | `00_run_config.json` exists and is non-empty |
| 01 | `01_role_file_discovery.json` exists |
| 02 | `02_state_inventory.json` exists |
| 03 | `03_message_event_inventory.json` exists |
| 04 | `04_condition_slices.json` has a non-trivial condition list |
| 05 | `05_state_mutation_slices.json` has a non-trivial mutation list |
| 06 | `06_receive_driven_single_steps.json` has receive steps |
| 07 | `07_send_single_steps.json` has send steps |
| 08 | `08_internal_event_single_steps.json` has internal steps |
| 09 | `09_error_abnormal_single_steps.json` has error steps |
| 10 | `10_single_step_coupling_closure.json` exists |
| 11 | `11_completeness_backtracking.json` exists and shows whether backtracking is required |
| 11.5 | `11_5_candidate_validation.json` exists and sets `ready_for_vulnerability_extraction` |
| 12 | `12_vulnerability_paths.json` exists after the 11.5 gate permits it |
| 13 | `13_tamarin_ir_contract.json` exists |
| 14 | `index.json` exists and covers all stage files |

## Running with GLM-5

Use the hosted GLM-5 service alias in a tool-capable session with file read/write/search access to the source tree. The published runs are single-run outputs: one final run per implementation per arm; no run-to-run variance estimate is claimed. See the repository `README.md` for the environment and for the reference G1/G2 API runner.
