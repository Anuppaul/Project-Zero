# Experimental method

Use the [automated R3 paired trial engine](benchmarks/README.md#automated-r3-engine) and the [paired trial protocol](benchmarks/README.md) and [task prompts](prompts/README.md). Archive the exact inputs before starting. Keep the original development record separate from prospective measurements.

1. Assign a pair ID. Freeze model version, reasoning settings, temperature, context, token and time caps, host, system libraries, compiler flags and validation environment. Alternate which method runs first.
2. Start a fresh context for each method. Give both the same task and only the relevant method instruction. No access to the reference solution. Count all setup instructions, tool responses and repairs charged to the model.
3. Save each response. Compile the source arm or decode literal bytes for the binary arm. Validate in disposable environments. Return equivalent failure evidence and stop on success or at the shared attempt or resource limit.
4. Record a single row per arm per pair in a copy of [the template](benchmarks/data/template.csv). Keep attempt-level records alongside the CSV. Mark missing measurements explicitly in a separate exclusion log. Report excluded pairs and causes.
5. Run the [reporter](benchmarks/report.py). Check pass counts before comparing ratios. Publish the individual trials, paired differences and uncertainty estimates before drawing conclusions from a study.

## Definitions

For each method divide total tokens, cumulative AI request milliseconds and cumulative elapsed milliseconds across all attempts by successful builds. A method without successes has no finite estimate. Include cached input once in total usage and record the cached subset separately. Never add reasoning tokens twice.

- Token reduction (%) = 100 × (1 − binary tokens per success / source tokens per success).
- AI speedup = source AI time per success / binary AI time per success.
- Delivery speedup = source elapsed time per success / binary elapsed time per success.

A speed ratio above one favors direct generation. These three measures describe different costs. Report runtime latency and executable size separately. The original CSV reporter supplies descriptive totals. The R3 engine also reports pair-bootstrap intervals, withholding an interval when too many resamples have no defined ratio.
