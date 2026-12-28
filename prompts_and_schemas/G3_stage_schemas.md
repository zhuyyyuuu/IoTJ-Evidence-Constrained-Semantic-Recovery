# G3 stage output templates

Extracted from `G3_pipeline_prompt.md`; the full prompt remains authoritative. These are JSON output templates (shape examples), not a complete JSON Schema validation suite. The shared evidence object is formalized in `shared_evidence_schema.json`.

| Stage | Output file | Top-level keys |
|---|---|---|
| `run_config` | `00_run_config.json` | `repo_root`, `created_output_dir`, `ignored_paths`, `included_special_paths`, `global_keywords`, `output_files`, `ready_for_next_stage`, `unresolved_items` |
| `role_file_discovery` | `01_role_file_discovery.json` | `role_detection`, `file_discovery`, `search_keywords_used`, `ready_for_next_stage`, `unresolved_items` |
| `state_inventory` | `02_state_inventory.json` | `state_variables`, `states`, `compound_states`, `ready_for_next_stage`, `unresolved_items` |
| `message_event_inventory` | `03_message_event_inventory.json` | `messages_or_events`, `aliases`, `ambiguous_events`, `ready_for_next_stage`, `unresolved_items` |
| `condition_slices` | `04_condition_slices.json` | `conditions`, `ready_for_next_stage`, `unresolved_items` |
| `state_mutation_slices` | `05_state_mutation_slices.json` | `mutations`, `side_effects`, `ready_for_next_stage`, `unresolved_items` |
| `receive_driven_single_steps` | `06_receive_driven_single_steps.json` | `single_steps`, `coverage`, `ready_for_next_stage`, `unresolved_items` |
| `send_single_steps` | `07_send_single_steps.json` | `single_steps`, `unknown_send_sites`, `ready_for_next_stage`, `unresolved_items` |
| `internal_event_single_steps` | `08_internal_event_single_steps.json` | `single_steps`, `ready_for_next_stage`, `unresolved_items` |
| `error_abnormal_single_steps` | `09_error_abnormal_single_steps.json` | `single_steps`, `ready_for_next_stage`, `unresolved_items` |
| `single_step_coupling_closure` | `10_single_step_coupling_closure.json` | `send_receive_pairs`, `receive_then_send_links`, `internal_to_send_links`, `error_to_send_links`, `orphan_receives`, `orphan_sends`, `adversary_injectable_receives`, `closure_gaps`, `ready_for_next_stage`, `unresolved_items` |
| `completeness_backtracking` | `11_completeness_backtracking.json` | `summary`, `gaps`, `backtracking_tasks`, `ready_for_vulnerability_extraction`, `ready_for_next_stage`, `unresolved_items` |
| `candidate_validation` | `11_5_candidate_validation.json` | `validated_candidates`, `mitigated_candidates`, `confirmed_candidate_refs`, `needs_backtracking_refs`, `ready_for_vulnerability_extraction`, `ready_for_next_stage`, `unresolved_items` |
| `vulnerability_paths_only` | `12_vulnerability_paths.json` | `vulnerability_paths`, `mitigated_candidates`, `not_expanded_branches`, `ready_for_next_stage`, `unresolved_items` |
| `tamarin_ir_contract` | `13_tamarin_ir_contract.json` | `do_not_generate_spthy`, `fact_candidates`, `action_event_candidates`, `rule_contracts`, `lemma_intents`, `source_mapping`, `unresolved_modeling_questions`, `ready_for_next_stage`, `unresolved_items` |
| `index` | `index.json` | `files`, `critical_findings`, `mitigated_candidates`, `critical_gaps`, `recommended_human_review_order` |

## Stage 11.5 addendum

Each candidate in `11_5_candidate_validation.json` may carry these additional fields:

`qos_stage_affected`, `acl_check_in_stage`, `acl_check_location`, `requires_runtime_acl_change`, `cross_broker_pattern`.

The complete template is in `G3_stage_schemas.json` under `stage_11_5_addendum_fields`.
