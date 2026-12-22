# Project Zero R7 · Linux dictionary lab

This is a local Python research tool extending the R6 reference bridge. The included ELF fixtures were written as direct machine bytes. No sample is executed. Run from the extracted package root on Linux with Python 3.11+.

## Offline replay

    cd framework/dictionary
    python3 zero.py build > rebuilt.json
    cmp rebuilt.json dictionary.json
    python3 zero.py lookup 0067
    python3 zero.py encode ../../pz3/pz3 > editor.json
    python3 zero.py validate < editor.json
    python3 test.py
    python3 test_discover.py

Optional local materialization after review and independent digest verification

    python3 zero.py save ca7af37f2669e3a991fb65b859040e2013fdc486175aef64980b7beb98dc6666 < editor.json
    cmp output/*.elf ../../pz3/pz3

Use an empty output directory. Save creates a non-executable file once. Basic header checks cannot establish safety. Never run untrusted binaries.

## Harvesting

The default sources.json contains three pinned, digest-checked Project Zero files. The CLI and calculators were also read through the GitHub connector and gave the identical dictionary. PZ3 was excluded. Rebuild with --online to fetch the approved paths over HTTPS. No credentials required for public files.

For a new public project, check the provenance and terms of the binary files individually. Run the following with an approved repository, full commit SHA and license label. Review candidates before adding them to a training lock. Keep holdouts separate.

    python3 discover.py OWNER/REPO COMMIT_SHA LICENSE_LABEL > candidates.json
    python3 zero.py build --online --lock candidates.json > next.json
    python3 zero.py lookup --dictionary next.json

Discovery inspects up to 64 executable-mode blobs from one GitHub tree. No release archives or source builds. The optional --local mode scans regular files below the package root including untracked files. Use only on a clean snapshot, and supply its correct revision. Metadata labels are caller assertions. Verify licenses and notices before sharing. Tree API behavior was tested with simulated responses. Live connector reads were tested separately.

The builder accepts 2–32 unique ELF64 x86-64 ET_EXEC samples up to 1 MiB each and 4 MiB combined. It counts 4, 6, 8, 12 and 16 byte windows in the first 16 KiB of each. Entries must occur in two distinct samples. Low diversity and zero-heavy patterns are filtered. Frequency and length determine rank. Up to 256 entries are kept. These may span headers, strings or instructions. They carry no function semantics. Changing the corpus can change IDs. A digest pins the entire dictionary.

## AI integration

    python3 -m venv .venv
    . .venv/bin/activate
    python -m pip install -r ../requirements.txt tiktoken==0.14.0
    python test.py --mcp
    python benchmark.py

For local stdio MCP clients use the absolute virtual environment Python executable as command and the absolute zero.py path followed by stdio as arguments. Request zero_contract, page zero_lookup by hex prefix or offset, then submit an exact manifest to zero_validate. Each dN expands to entry N. The local bridge also accepts literal hHEX, zCOUNT and cDISTANCE,COUNT. The model supplies all offsets and layout. Save is CLI-only. No remote model receives the full catalog automatically. Requested entries are visible to the connected client. Cloud clients need a supported connection to the machine. The SDK smoke test passed with a Pydantic lifespan warning. Live desktop clients were not tested.

## Measurement

results.csv compares compact JSON using the same h and z fallback on both sides. The dictionary side includes its digest. The greedy encoder does not minimize tokenizer cost. Each expansion matched the original bytes. For each file, 10 warmups preceded 100 in-memory Python expansions measured with perf_counter_ns. Timing excludes JSON parsing, network, file I/O, validation, startup and AI generation. Offline o200k_base measures the saved JSON, excluding lookup traffic and prompts. No new app was generated.

The optional external holdout in results.csv is named sample. It is excluded from this package. To replay, obtain the file at the pinned revision, check the digest against the CSV, and pass its path as an additional argument to benchmark.py.

https://github.com/golang/go/blob/282cd3283846a96e860bb55599e9c001bf81d226/src/debug/elf/testdata/gcc-amd64-linux-exec

PZ3 shares loader ancestry with the calculators. The external sample tests transfer across projects. Neither demonstrates a general speed or token advantage. No native decoder, semantic component extraction or automatic prompt-to-app generation is included.
