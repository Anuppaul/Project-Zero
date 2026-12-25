# R27-A — Model-neutral author, validate, repair and save
The host adapter exposes frozen native Core/SDK functionality through direct CLI (no MCP dependency) and an optional extension to R24-B's actual MCP stdio server. The native execution path is machine bytes only. [ABI](ABI.md) · [Model instructions](MODEL.md) · [Host compatibility](HOSTS.md) · [Report](../research/R27-A.md).

## Direct CLI
From repository root:
```sh
python3 -S r27a/author.py contract
python3 -S r27a/author.py build r27a/fixtures/v1.pzs
python3 -S r27a/author.py validate r27a/fixtures/v1.elf
python3 -S r27a/author.py repair r27a/fixtures/forward.pzp \
  --before 3be4f9f83a191445fd864b81a8ffcf15db52989acbe4278c7f016ab5586365a4 \
  --after 890650e075f4fcee14269c42102a40a3810ebed25e9886d43e67a71f0443fe32
python3 -S r27a/author.py save r27a/fixtures/v2.elf \
  --sha256 890650e075f4fcee14269c42102a40a3810ebed25e9886d43e67a71f0443fe32 \
  --out /tmp/pz-author-artifacts
```
Build/repair return JSON containing exact image bytes in base64; no implicit artifact publication. The example saves the already reviewed v2 fixture. For a new candidate, extract image_b64 as raw bytes to an explicitly chosen temporary file and pass its independently confirmed SHA-256 to save. Output mode 0600; separate authorization and isolated testing are required before execution.

## Optional MCP client compatibility
Install existing requirements in a suitable venv (`r24b/requirements.txt`). Configure a local MCP stdio client capable of launching the following command (replace paths with absolute paths):
```json
{"mcpServers":{"project_zero":{"command":"/path/to/venv/bin/python","args":["/path/to/repo/r27a/server.py","--out","/path/to/private-artifacts"]}}}
```
Call pz_author_contract first; then supply complete explicit literal PZSDK01, validate, test only with separate reviewer authorization, supply exact PZPAT01 repair with expected digests, and explicitly authorize save. The older three MCP tools remain available. Server never executes input executable code. No requirement for repository access by the protocol client: contract returns the exact pinned catalog bytes and wire field descriptions. No hosted model or desktop client access was used to test this milestone.

## Acceptance
ByteTally spec: no args, read stdin to EOF <=65536 bytes, exit 0 with 16-byte LE total bytes and LF count; oversize exit 2, invalid argc 1, I/O 3. The retained v1 counts CR instead of LF; actual defect observed before native patch. The one-byte forward repair and exact inverse tested. Separate reviewed v2 tests compare against independent count oracle. Both 685-byte ELF builds use R26-B read_some/write_all. Run `sh r27a/verify.sh` with Python, pinned MCP SDK 1.29.0 and Linux namespace/chroot support. No C benchmark.
