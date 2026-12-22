# Contributing

Start with a reproducible task, an expected outcome and a failing case. Keep changes to the binary separate from measurement or presentation changes.

1. For the direct arm edit literal bytes in machine-code/pz001.hex. Record offsets and rationale. Never generate instructions or repair offsets with a compiler, assembler or linker.
2. Decode into a new file using the [reproduction guide](REPRODUCIBILITY.md). Review changes before updating both executable paths, both hex paths and SHA256SUMS.
3. Run the verification and GUI tests. Include results, known failures and runtime dependencies in the pull request.
4. Keep exploratory results separate from measured trials. Include failures and redact secrets. Confirm that you can distribute each contribution under the applicable [terms](licenses/README.md).

Propose incompatible format changes or a new benchmark task in an issue before comparing results. Report potential vulnerabilities through the [security process](SECURITY.md).
