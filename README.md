# Jagadish-ai-sre-outer-loop-feedback-lab

By Aventure Cloud

## Closing the Outer Loop: Production Knowledge to Change Gate

Production knowledge — service fragility, past incidents, blast radius, and
SLO burn — flows back into pull-request and deployment decisions. A proposed
change is scored against that knowledge, risky change patterns add points,
canary and rollback plans subtract them, and the gate returns allow, warn,
or block with plain-English reasons. Postmortems become tracked actions:
a new gate rule, a regression test, an early-warning alert, or a corrected
blast-radius map. Prevention before ship, instead of response after failure.

All data is fictional (NorthHarvest-style services) and offline. Standard
library only; no keys, no live services, nothing is deployed or contacted.

## Run it

```bash
python3 scripts/demo.py
python3 scripts/eval_gate.py
uv run --with pytest python -m pytest -q
```

The demo prints the real behaviour of the code. The evaluation gate checks
that behaviour and prints PASS only when every check holds.

## Layout

- `ai_sre_outer_loop_feedback/core.py` — the implementation
- `tests/test_core.py` — the test suite
- `scripts/demo.py` — runnable demonstration
- `scripts/eval_gate.py` — evaluation gate

## Honest limits

A deterministic scoring simulation over supplied production-knowledge data.
It does not read real telemetry, repositories, or incident systems, and its
weights and thresholds are teaching choices, not measured failure
probabilities. A real gate needs calibrated history, human override with
audit, and evaluation against past changes before it may block anyone.
