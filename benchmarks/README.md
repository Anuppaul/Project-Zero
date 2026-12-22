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

## Automated R3 engine

The engine runs the prospective experiment with OpenAI's [Responses API](https://platform.openai.com/docs/api-reference/responses) and a frozen Linux x86-64 Docker evaluator. No API credentials or reference artifacts are supplied to the model. The binary arm only decodes literal bytes. The source arm compiles the returned C file using GCC, `-std=c17 -O2 -Wall -Wextra` and the GTK 3 pkg-config flags.

### Setup and preflight

Run from an isolated, disposable Linux x86-64 VM with Docker and Python 3.10+. No Python packages are needed on the host.

```sh
python3 benchmarks/run.py build-image
python3 benchmarks/run.py preflight
python3 tests/test_benchmark.py
```

Preflight uses the existing reference calculator and a trusted C fixture to confirm both evaluator paths. A new study automatically runs this check before contacting the model. It makes no model requests and generates no research measurements.

### Run prospective trials

Set OPENAI_API_KEY securely in your environment. Choose a model snapshot available to your account. Use the same exact returned model ID for both arms. If the requested identifier differs from the ID returned by the API, declare the latter with `--expected-model`. Freeze a compatible reasoning effort and/or temperature if the model supports those settings. The example caps below are study design choices, not measured results.

```sh
python3 benchmarks/run.py run --dir runs/pz001-study \
  --model "$PZ_MODEL_SNAPSHOT" --pairs 30 --attempts 3 \
  --tokens 60000 --output-tokens 12000 --seconds 600
```

This command makes paid API requests. Each arm starts fresh. Odd-numbered pairs run source first and even pairs run binary first. The provider returns actual input and output usage, with cached input and reasoning subsets when available. The total-token cap is enforced against observed usage. The output limit is sent to the API, but the full input token count is only known after the response, so total usage may exceed the cap on the last request. That usage is retained and the arm fails. A transport timeout may be billed without returned usage and is marked incomplete. AI time measures request wall latency including network, not accelerator compute time.

The engine stores each exact request, response, candidate artifact, measurement, evaluation and final arm status. The model receives bounded diagnostic text and the previous response for a correction attempt. No automatic code or machine instruction repair is performed. The evaluator image ID, environment, prompts, code fingerprints and caps are recorded in plan.json. Build image resolution is frozen for that study; save the image separately if long-term reproduction requires it.

Resume with the same command and directory. Completed arms are skipped. An interrupted arm stays incomplete because the outstanding request may have consumed unknown tokens. A configuration change requires a new study directory. Reports are created even when interrupted normally with Ctrl+C; recompute after a crash.

### Reports

```sh
python3 benchmarks/run.py report --dir runs/pz001-study
python3 benchmarks/report.py runs/pz001-study/trials.csv
```

- report.md — human-readable comparison.
- summary.json — complete and excluded pairs, token/time totals, correction usage, cache and reasoning subsets, pass rates, ratios, paired differences and reproducible bootstrap intervals when defined.
- trials.csv — complete pairs in the original reporter's format.
- pair-NNN/{source,binary}/attempt-NN — raw evidence. Each pair is independently archived.

Failures in fully measured pairs count toward resources spent per successful build. Missing measurements, model drift, evaluator infrastructure errors and interrupted arms exclude the whole pair and are reported explicitly. No numerical comparison is possible for a method with zero successes.

The container runs non-root with read-only root and input, temporary writable filesystems, no network, dropped capabilities, no new privileges, and memory, CPU, process and file-size limits. It receives only a candidate file. Containers share the host kernel and do not prove malicious code safe. Run on a disposable VM without sensitive data. Acceptance tests verify the task's observable behavior, not arbitrary adversarial correctness. Raw records are private by default and runs/ is ignored by Git. Review before publishing.

CI uses synthetic provider fixtures to exercise both paths, including a failed first attempt and repair. Synthetic usage counters are tests of accounting, not research findings.

## R4-A offline comparison for PZ-002

[Measure stored calculator representations](r4a/README.md) using two tokenizers without model calls. The [CSV](r4a/results.csv) is separate from the live study.

## Binary-native token comparison

[Run PZN1](native/README.md) to compare native IDs, packed sizes and Base64 transport costs on PZ-002 and C. This offline experiment is independent of hosted trials.

## R4 hosted live study

The [R4 GitHub Actions workflow](../.github/workflows/r4-live.yml) runs all 30 pairs
on one Ubuntu x86-64 runner and publishes the measurement evidence as a workflow
artifact. Add the repository's `OPENAI_API_KEY` secret under Settings → Secrets
and variables → Actions. Never put keys in Git, workflow inputs, or prompts.

Select **R4 live comparative benchmark** in Actions and choose **Run workflow**.
The default model is `gpt-6.1-terra` with medium reasoning. A capability probe
checks access and captures the returned model identifier before the trials.
The probe is excluded from study totals. The actual model ID, exact prompts,
engine hashes, image ID, and resource limits are frozen in the run plan.

The workflow uses 30 pairs, three attempts per arm, 60,000 observed total tokens
per arm, at most 12,000 output tokens per attempt, and a 300-second arm deadline.
The shorter deadline allows the 60 arms to fit in the hosted job timeout.
The workflow makes paid API requests. The limits are not an exact billing cap.
It does not run on ordinary commits. Failed/incomplete arms are documented
and never silently replaced with simulated measurements.

The default downloadable `r4-measurements-*` artifact includes the plan,
summary, CSV, Markdown report and per-attempt usage, latency and validation
metadata. Generated code, raw responses and diagnostic text are excluded from
this export. The public repository's workflow artifacts may be downloadable
by readers. Enable the optional raw upload only when disclosure of the public
calculator task and generated responses is intended; otherwise run locally to
retain the complete private evidence.


## Historical R4–R5 benchmarks and next direction

See the [evidence index](../research/evidence/README.md) for frozen original archives and raw measurements. Different tasks, models and token formats are not interchangeable. The [R6 framework](../framework/README.md) will measure existing AI provider usage separately from representation IDs.
