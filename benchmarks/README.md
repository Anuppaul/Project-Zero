# PZ-001 paired trials

Use the same clean model version, reasoning setting, host, GTK 3 runtime, task and tests. Start each arm with fresh context. Alternate order across 30 pairs. Give each arm three attempts with an identical time and token cap declared before the run. Preserve provider usage records, errors, settings, prompts and tool logs per pair. Exclude neither failed attempts nor failed trials.

**Shared task** — Produce a Linux x86-64 GTK 3 calculator titled Project Zero / PZ-001. Arrange a heading, two unsigned decimal entries, Add +, Clear and a result label vertically. Accept 1–9 ASCII digits per field, including leading zeros. Show “Result: -” initially and after clearing both entries. Show “Result: N” for a valid sum or “Enter 1-9 digits in each field.” for invalid input. With two arguments print that same result line and exit successfully without opening a window.

- Source arm: emit C source and use the host C compiler and GTK 3 development files.
- Binary arm: emit the entire ELF as offset-addressed literal hex, zero filling gaps. No generated application source, assembler, compiler, linker or automatic instruction/address repair. Use the same system libraries. Keep the reference implementation out of both contexts.

Run each artifact in an isolated disposable VM. For both arms use the terminal cases from tests/check.py after the reference-only digest and byte checks, and run tests/gui.py. Keep the artifact path identical. A pass requires all functional tests. Set missing measurements aside as incomplete and report their count. Never substitute zeros.

Record one row per arm per pair with this header:

```csv
pair,arm,tokens,ai_ms,elapsed_ms,passed
```

Use source or binary for arm, 1 or 0 for passed. Sum provider total input and output tokens across all attempts including corrections and tool feedback. Count reasoning once if already included in output. Record cache usage separately. Measure AI request time cumulatively and wall time from first request through validation or exhaustion, including build or serialization. Use a monotonic clock. Run `python3 benchmarks/report.py trials.csv`.

Report total resources spent divided by successful builds for each arm. The primary metric is percentage token reduction relative to source. Secondary ratios divide source time by binary time, separately for AI and end-to-end time. Inspect pass rates alongside these estimates. A lower pass rate weakens any claim of equivalence. No trial results are bundled.
