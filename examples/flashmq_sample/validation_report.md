# Citation validation report — FlashMQ sample

Input: `merged_records.json` (the four-group view derived from the stage JSONs).
Checked against: the FlashMQ source tree at revision `1367d54`; the source tree is not redistributed.

| Layer | Result |
|---|---:|
| Records | 148 |
| Structural provenance (file, line range, function) | 148/148 (100.0%) |
| Records with a checked snippet | 125 |
| Exact snippet match | 8/125 (6.4%) |
| Combined fully valid | 31/148 (20.9%) |
| Failure reason | `snippet_mismatch`: 117 |

## Interpretation

All 148 records resolve to an existing file, an in-range line span, and a present function name. The published G3 stage output uses short **evidence summaries** in its `snippet` field; it does not always reproduce source text verbatim. Consequently, the exact-snippet layer reports mismatches, while the structural layer passes. The validator keeps the two layers separate so that a summary string is not silently treated as a verbatim code citation. Use `esr-cli validate --strict ...` if exact snippet matching is required.

## Per-group summary

| Group | Records | Structural valid | Snippet checked | Snippet exact | Combined valid |
|---|---:|---:|---:|---:|---:|
| states | 20 | 20 | 20 | 3 | 3 |
| condition_slices | 30 | 30 | 30 | 0 | 0 |
| state_mutations | 26 | 26 | 26 | 3 | 3 |
| single_steps | 72 | 72 | 49 | 2 | 25 |

The per-record results are in `validation_report.csv`; the full machine-readable result is in `validation_report.json`.
