# PZ-BGF protocol design (R6-A proposal)

R6-A implements the local PZ-BGF/1 subset. See [host setup](CONNECT.md). Initial architecture: x86-64 Linux ELF, little endian.

## Conversation lifecycle

1. User gives a natural-language app specification. Host supplies the target ABI and byte-token contract to existing AI.
2. AI chooses instructions and layout itself and returns a versioned byte manifest or submits explicit literal records via authorized tools. No generated source or expression DSL is evaluated by the writer.
3. Framework expands lossless representations into the exact bytes; checks declared length, bounds, target format and hash if supplied. It never chooses instruction opcodes or fixes addresses on the model's behalf.
4. Structural checks and disassembly return diagnostics. Execution only when authorized and in an isolated environment; cap resources and remove secrets/network by default. Independent fixtures decide pass/fail.
5. If necessary, AI returns explicit byte replacements with before/after hashes, and tests repeat under the same attempt budget. A repair record is still AI output and its token/time cost is counted.

## Proposed literal record contract

A versioned manifest declares target, dictionary digest, byte length and ordered literal records: hex bytes, dictionary ID, zero-run length, or backward copy distance/length. The byte writer may perform only exact expansion, not compute relocations/branch offsets, assemble instruction names, interpret high-level algorithms, or retrieve an app. Copy may refer only to bytes in the current output. Unknown record types, dictionaries, out-of-bounds copies, huge outputs and mismatched digests fail closed. A future wire encoding can optimize actual host tokenizer costs without changing expansion semantics.

A dictionary entry is a literal byte sequence, not a macro that computes addresses, invokes application behaviors or expands a prebuilt application. Target app assets or large reusable app blocks are not vocabulary entries in the full-program arm. A system UI library is a runtime dependency, disclosed explicitly.

## Measurements

Track separately: representation IDs, actual provider token usage (where available), prompt/dictionary/repair counts, wall generation time, decode time, compiler time for source arm, valid output rate, functional coverage, files and runtime dependencies. No conversion of custom IDs into hosted-model token counts. Measure transport overhead for each adapter rather than assuming that smaller byte encodings use fewer model tokens. Preserve failures, no post-hoc removal of negative studies.

## PZ-BGF/1 local transport

Use pz_contract for the machine-readable schema. A manifest has exactly version "PZ-BGF/1", target "linux-x86_64-elf", size (64 to 1048576 bytes), and records (1 to 8192 strings). Each record is h followed by lowercase hex byte pairs, z followed by a positive decimal zero count, or c followed by positive decimal distance and count separated by a comma. Counts are canonical with no leading zeros. Overlapping copies read from the growing byte stream. Dictionary references are reserved for a later version. pz_validate returns the digest of the expansion. pz_save checks the same manifest against the supplied digest and writes once. The broader lifecycle above remains a proposal.
