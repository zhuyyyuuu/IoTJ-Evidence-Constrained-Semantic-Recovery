# Scripts

- `compute_e1_stats.py` — reads `../data/E1_28.csv`, `../data/E1_112.csv`, and `../data/e1_validation_counts.json`; recomputes E1 yield, deltas, the implementation-level cluster bootstrap (`B=2000`, `seed=42`), Validator/backtracking counts, and pilot consistency. Standard library only.
- `plot_e1_rates.py` — regenerates `../docs/e1_validation_rates.png`; requires `matplotlib`.
- `verify_frozen_reference.py` — checks the 114-row reference, 14-scope summary, Layer 2 zeros for ProtocolGPT, and the reference hash.

Run from the repository root:

```bash
python scripts/compute_e1_stats.py
python scripts/verify_frozen_reference.py
python scripts/plot_e1_rates.py
```

All paths are relative to the repository root. The scripts make no network calls and use no credentials.
