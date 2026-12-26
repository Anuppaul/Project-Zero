# Project Zero DBES · Optional verified host overlay 1.1.0-lab.1

This detached Linux x86-64 public laboratory overlay preserves the R28-M host scripts and R28-L dispatcher byte-for-byte. It does not contain or replace the R28-K control archive or signed managed payloads.

Install using the **separately trusted** R28-N native deploy/recovery bootstrap. The overlay directory is private 0700. After native `inspect` confirms the exact published tree, use the overlay's host scripts with the already installed, exact R28-K control directory and signed active 1.1 managed release:

```sh
python3 -B "$overlay/host/author.py" --control "$control" --parent "$managed" --anchor "$anchor" --version 2 contract
python3 -B "$overlay/host/server.py" --control "$control" --parent "$managed" --anchor "$anchor" --out "$output"
```

The packaged host defaults to the exact sibling `r28l/dbes-control-run`. Verify the separately published archive/bootstrap digests using a trusted channel; neither this archive nor the control archive has a separate production signature. Native administrative tools, payload deployment and authoring retain their original ABIs, and generated candidates never execute in the host adapter. The optional Python interpreter, scripts and dependencies remain trusted; native bootstrap verifies installed bytes but is not an operation-wide host interpreter launcher. Keep the published overlay immutable and use trusted local administration. The `mcp==1.29.0` dependency is optional for MCP only; no packages are downloaded automatically. See docs for upstream contracts; their repository-relative links are retained as exact source documents.

No production key custody, hostile same-UID or namespace guarantee, physical power-loss guarantee, desktop/hosted acceptance or dependency certification.
