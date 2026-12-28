# G3 vulnerability report format

Write `VULNERABILITY_REPORT.md` after Stage 14. Report only candidates that survived the Stage 11.5 validation rules. Keep mitigated candidates in their own subsection; do not present them as confirmed vulnerabilities.

For each reported item include:

1. **Identifier and classification** — report ID, vulnerability type, severity (or a clear severity rationale), and the affected implementation/revision.
2. **Location** — source file, function, and line range. Include the exact source excerpt used as evidence.
3. **Defect description** — what the implementation does and which required guard, check, ordering, or rollback is missing or wrong.
4. **Attack vector and preconditions** — adversary-controlled input, message sequence, protocol version, compile flags, runtime configuration, or other required conditions.
5. **Security impact** — which security property is at risk and the observable consequence.
6. **Reachability and validation status** — confirmed/unconfirmed, evidence that blocking guards were checked, and any unresolved assumptions.
7. **Refinement notes** (if applicable) — how the claim or the model was revised after validation. Distinguish the initial interpretation from the revised one.

Also include:

- A short summary table of confirmed items, mitigated candidates, and unresolved candidates.
- A separate section for any incremental findings relative to an earlier run of the same implementation, if the report is produced as an incremental run.
- Source references for every claim; no unsupported inference from protocol specifications alone.

The report is a human-readable companion to the stage JSON files, not a replacement for them. Stage JSON remains the machine-readable record.
