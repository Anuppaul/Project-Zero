# R27-C — actual client acceptance (partial; external gates open)

This is an external verification overlay, not a replacement runtime.
The R26-G archive, Core, SDK, R27-B native sealed gateway, and R28/R29
release authority are unchanged. No compiler, assembler or new native
runtime dependency. R27-B contract display metadata now correctly names
the pinned catalog file rather than the final component name.

## Reproduce

Prerequisites: Linux x86-64, Python 3 with local MCP SDK (observed 1.29.0),
Node.js (observed v24.24.0), Codex CLI (observed 0.172.0-alpha.2).
The Node client has no npm package dependency. All scratch paths are
inside the checked-out project; no model turn, credential forwarding,
user-home config edit, or candidate execution by R27-C.

```sh
./r27c/verify.sh
./r27c/verify.sh --require-thread
```

The first command reports partial acceptance honestly; it exits zero
only if all available tests pass. The second exits 3 if the actual
read-only Codex thread is blocked. A successful strict replay requires
the Codex thread plus real calls to all ten tools, checking native
outputs against known fixtures, explicit save and duplicate refusal.
It still does not certify hosted model generation or physical UI.

To preserve **only sanitized evidence** from a physical desktop:

```sh
python3 r26g/verify_archive.py r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz \
  --archive-sha 0b8394461586c39d83f431b81268009c33bacd1f274c1e0f10ce3226968c021b \
  --manifest-sha 181ce42d09a6874de9d49f8c0ea7725ffa568b10660a78b4063b7b4beab52035 \
  --out ./sdk-r27c-private
python3 r27c/codex-client.py --kit ./sdk-r27c-private \
  --work ./r27c-local-client-run --report ./codex-local-evidence.json --require-thread
```

The work path must not already exist. Return the JSON report, not the
private work directory, config, raw stderr, logs or credentials. This
uses an isolated new CODEX_HOME and never modifies the user's actual
Codex registration. No sandbox bypass. Use the normal auth and approved
provider/client setup separately for genuinely model-generated evidence.

## Acceptance matrix

| Gate | Result here |
|---|---|
| R27-B regression and native byte identities | 126/126 replay passed |
| Independent Node MCP wire interoperability | 59/59 passed |
| Actual Codex CLI registration and app-server tool discovery | 16/16 groups passed |
| Actual Codex read-only thread and tool calls | BLOCKED (bubblewrap namespace permissions) |
| Hosted AI model-generated end-to-end workflow | Not tested; provider access required |
| Physical Ubuntu 26.04 desktop/client/accessibility | Not tested; physical machine evidence required |

The Codex app-server interface is experimental; compatibility is
limited to the version observed, not a promise for future versions.
Local Node is a test client, not a model provider. The observed MCP
dependency warning is retained as a limitation; functional results do
not establish dependency or production trust.

[Research report](../research/R27-C.md).
