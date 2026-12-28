# Prompts and schemas

These are cleaned prompt templates and JSON Schemas for the three E1 arms.

| Arm | Prompt | Purpose |
|---|---|---|
| G1 Direct | `G1_direct_prompt.txt` | Single-pass free-form semantic recovery over the source tree. |
| G2 Schema | `G2_schema_prompt.txt` | Single-pass recovery constrained by the four semantic record groups. |
| G3 Ours | `G3_ours_prompt.md` | Staged recovery with Scanner, Slicer, Validator, Coupler, closure check, and targeted backtracking. |

Schema files:

- `semantic_record.schema.json` — states, conditions/security checks, state mutations, and single steps.
- `shared_evidence.schema.json` — source-evidence object.
- `ir_rule_contract.schema.json` — IR rule contract with `L_rho`, `K_rho`, `A_rho`, `R_rho`, `Pi_rho`, and lemma intents.
- `G3_stage_schemas.json` — stage output templates for G3.
- `G3_stage_schemas.md` — stage-to-file index.

Supporting files:

- `G3_runbook.md` — stage order, gates, and execution discipline.
- `G3_report_format.md` — report-format guidance.

All runs in the paper use the hosted **GLM-5** service alias in a tool-capable CLI harness with a hard maximum of 80 turns. The prompts and schemas do not contain credentials or local paths.
