# PZ-AUTHOR/1 model-neutral host contract
Host compatibility layer for Linux x86-64 native Core and SDK. Python is external host/request framing, subprocess control, diagnostics and publication only; no instruction selection, compiler, assembler, linking, patching or candidate execution in the adapter. Native pz-sdk and pz-core perform actual operations; trusted stable installed paths and exact SHA-256 verified before invocation. Candidate runtime has no host dependency.

## Operations
Canonical standard base64 binary fields, lowercase 64-hex independent expected SHA-256 strings. Direct CLI accepts raw request/artifact files instead of JSON base64. Result has ok, phase, executed=false; successful build/validate/repair has raw image_b64, size, sha256, native inspection and saved=false. Refusal includes error, phase, native_exit (null if host framing/authority/timeout), optional native inspection status; no returned candidate or path on refusal. No operation executes candidate code. Contract lists exact catalog bytes, descriptor metadata, wire layout, service ABI and native status mapping without repository access.

| Tool | Arguments | Native operation |
|---|---|---|
| pz_author_contract | none | fixed independently pinned catalog/format metadata |
| pz_author_build | request_b64 | PZSDK01 using exact R26-B catalog pin, then PZINSP01 |
| pz_author_validate | image_b64 | strict raw ELF inspect |
| pz_author_repair | patch_b64, before_sha256, after_sha256 | PZPAT01; separate expected before/after identities and strict inspect both images |
| pz_author_save | image_b64, sha256 | exact digest, strict inspect, native receiver then exclusive mode-0600 save |

Bounds: ELF 1 MiB, SDK request <0x204000 bytes, patch <=2,101,336 bytes. Exact wire bounds and ABI in R26-A/R26-B/R25-C/R25-D. Host tool deadline 15 seconds per native subprocess; no claim of hard end-to-end MCP request deadline or hostile parser safety. Native refusal stdout is discarded except structured inspector diagnostic. SHA identity does not prove trust or safe instructions. Candidate authorization remains separate from save. Native patch requires explicitly supplied expected result bytes digest; adapter does not infer patch or generate missing instructions. To reverse provide a separate inverse patch.

Save accepts only strict raw canonical native ELF, verifies exact digest and native receiver output bytes/mode, then uses same-filesystem exclusive hard link under caller-selected private owned mode-0700 root with trusted stable ancestors. No replace, symlink output refusal, no chmod or run, no physical-durability claim. Temporary output cleanup on normal returns, not guaranteed after abrupt termination. Older R24-B pz_contract/pz_validate/pz_save remain unchanged for backwards compatibility (basic rather than strict ELF checking); use pz_author_* for this new contract.

Direct CLI requires Python standard library only. MCP compatibility additionally needs pinned MCP SDK 1.29.0, using the actual existing R24-B stdio server and client helpers; local trusted client only. Generic MCP stdio transport is not proof of support by every desktop/hosted provider. No remote service or credential handling.
