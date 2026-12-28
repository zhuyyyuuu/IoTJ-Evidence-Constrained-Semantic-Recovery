# Data dictionary

All CSV headers are English. The tables contain aggregate or source-anchored evaluation data; third-party source trees and raw execution logs are not included.

| File | Contents |
|---|---|
| `E1_28.csv` | Per-implementation G1/G2/G3 valid and assessed counts, G1 protocol-relevance exclusions, and paired G3−G2 differences. |
| `E1_112.csv` | 28 implementations × State, Message/Event, Guard, Effect with raw G1, G2, and G3 counts. |
| `e1_validation_counts.json` | Frozen aggregate counts used by the statistics script, including Validator rejections, backtracking additions, and pilot judging-pass consistency. |
| `closure_gap_audit_28.csv` | Per-implementation closure-gap audit with initial gaps, resolved/partial/unresolved categories, bounded exceptions, post-backtracking entries, and final unresolved totals. |
| `behavior_checkpoints_69.csv` | Complete 7-scenario, 69-checkpoint behavioral representation table. |
| `comparative_eval/README.md` | Definitions and scope notes for the frozen 14-scope comparative evaluation tables. |
| `comparative_eval/reference_14_frozen.csv` | 114-row frozen transition reference for 14 protocol scopes. |
| `comparative_eval/14_scope_summary_primary_frozen14.csv` | Per-scope primary P/R/F1 mean and SD for the 14-scope frozen reference. |
| `comparative_eval/mean_layer2_frozen14_fixed.csv` | Per-scope Layer 2 branch-level summary (three-run mean). |

## E1 conventions

`E1_28.csv` uses lowercase implementation keys. `E1_112.csv` uses the same keys. Category labels in `E1_112.csv` are `State`, `Message/Event`, `Guard`, and `Effect`. The tables also preserve `revision_kind`, the G3 main-file/verdict accounting columns, and the G1 supplement flag used by the toolkit.

G1 is filtered to 3,555/3,658 after excluding 236 explicitly protocol-irrelevant correct records; 147 untagged correct records are retained (G1 raw totals: 3,791/3,894). G2 is 3,665/3,764; G3 is 4,779/4,840. The total assessed denominator is 12,262.

## Closure provenance

The closure audit is derived from the 28 implementation closure records. The initial 435 gaps comprise 381 fully resolved, 21 partially resolved, 26 unresolved in scope, 2 external, and 5 bounded exceptions. Backtracking generated 3 additional resolved entries and 6 additional unresolved entries; the final unresolved set is 34 (32 in scope and 2 external). Three post-backtracking resolved entries are tracked separately and are not part of the initial 435.

## Behavioral checkpoints

The 69 checkpoints come from the combined MQTT (39) and CoAP/DDS (30) checkpoint tables. Classification labels are `Both`, `Ours`, `Base.`, and `None`. The aggregate counts are 40 / 22 / 4 / 3. Baseline labels are `MQTTactic`, `CoAPDialect`, and `DDS-SecurityVerif`.
