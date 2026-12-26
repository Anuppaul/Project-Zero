# R27-B — versioned native SDK authoring (bounded laboratory overlay)

The native R26-G SDK kit remains unchanged. This optional local host
adapter exposes two explicit model-neutral contracts; no model, source
compiler, assembler, implicit instruction selection, candidate execution
or hosted provider is involved. The default CLI contract is PZ-AUTHOR/1.

| Contract | Catalog | Native build command | MCP prefix |
|---|---|---|---|
| PZ-AUTHOR/1 | exact eleven-entry R26-B snapshot | build | pz_author |
| PZ-AUTHOR/2 | exact twenty-entry R26-G canonical catalog | build-v2 | pz_author_v2 |

Setup from repo root, with Python 3 and a private parent:

```sh
python3 r26g/verify_archive.py r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz \
  --archive-sha 0b8394461586c39d83f431b81268009c33bacd1f274c1e0f10ce3226968c021b \
  --manifest-sha 181ce42d09a6874de9d49f8c0ea7725ffa568b10660a78b4063b7b4beab52035 --out ./sdk-private
python3 -S r27b/author.py --kit ./sdk-private --version 2 contract
python3 -S r27b/author.py --kit ./sdk-private --version 2 build ./sdk-private/requests/text-fingerprint.pzs
```

CLI returns exact base64 candidate, digest and native structural report,
not an executable on disk. Explicit save takes the raw reviewed ELF
file, expected digest and an owned 0700 output directory. For MCP stdio
(optional observed MCP 1.29.0), configure the client to launch:

```sh
python3 r27b/server.py --kit ./sdk-private --out ./reviewed-output
```

Call the chosen contract first; build requires complete exact PZSDK01
requests. Full pinned ABI text and exact catalog bytes are returned,
including component descriptors. Validation, repair and save use the
same version-independent native Core. Requests with another catalog
fail closed; no automatic rebase. The five original author tool names
remain. The three R24-B PZ-BGF legacy transport tools are not included
in this kit-only overlay: use their existing R27-A/R28-D server, whose
frozen inputs and authority are unchanged. The independent add64
catalog remains available through the kit's native selector, not v2.

Run `./r27b/verify.sh` for exact rebuild, case-matrix replay and
actual MCP stdio tests. See [security boundaries](SECURITY.md) and
[research report](../research/R27-B.md).
