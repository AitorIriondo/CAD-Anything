---
type: regex
target: files
pattern: "EVAL (PASS|SKIP) video-tiny-house"
match: contains
weight: 3
---

The repository's deterministic checks (evals/run_checks.py) passed on this run's outputs: the line comes from the
grade.txt the run wrote with them.
