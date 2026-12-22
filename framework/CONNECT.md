# Connect Project Zero to a host

Use Python 3.11+ in a persistent virtual environment. From the project root run the following on Linux or macOS.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r framework/requirements.txt
python framework/test_bridge.py
python framework/bridge.py config --host codex
python framework/bridge.py config --host claude
```

On Windows use `py -3 -m venv .venv` and replace `python` with `.venv\Scripts\python.exe` in the commands above. Generate snippets on the machine hosting the client. Keep the folder and virtual environment in place. Merge only the project_zero entry into the existing configuration, preserving other servers. The generator prints absolute paths and leaves settings untouched.

| Host | Attach | Evidence |
|---|---|---|
| Codex | Merge TOML into ~/.codex/config.toml or add the printed command and args in MCP settings | Codex CLI parsed config, SDK stdio round trip passed. Desktop UI pending |
| Claude Desktop | Merge JSON into claude_desktop_config.json via developer settings | SDK stdio round trip passed. Desktop UI pending |
| VS Code | Use --host vscode and merge into .vscode/mcp.json | SDK stdio round trip passed. UI pending |
| Other stdio clients | Use --host generic, adapt the command and args to host settings | SDK stdio round trip passed |
| API without MCP | Use the contract and JSON stdin commands below in your application | Local CLI round trips passed. Provider callbacks remain host work |
| Remote MCP clients | Requires a separately deployed authenticated adapter | Pending |

Restart or reload the host and enable the server. Ask “Use Project Zero and call pz_contract. Tell me the target and limits.” Expect PZ-BGF/1, linux-x86_64-elf, 1 MiB. For binary tasks, add [the short instruction](ATTACH.md) to project instructions if the host ignores MCP server instructions. Tool selection and permissions depend on the host. Record host name/version, OS, tool discovery, validation and byte identity before marking a desktop supported. Report any failure.

## JSON API fallback

Run `python framework/bridge.py contract` and supply its instructions and schema to the model. Pass the returned JSON object as UTF-8 on stdin to `python framework/bridge.py validate`. After review, use `python framework/bridge.py save --sha256 DIGEST < manifest.json` with the returned digest. Never interpolate model text into shell commands. The CLI works without the MCP dependency. No provider key is needed by the bridge.

## Limits

R6-A is a local stdio adapter. It creates files under ~/ProjectZero/artifacts by digest with exclusive creation. Use --out only as a host launch argument. Model requests cannot select a path. Files are created with mode 0600 on POSIX. Tools do not execute artifacts. Basic ELF checks cover format, table bounds, load segments and entry mapping. They cannot establish correctness or safety. An untrusted client can still consume disk by repeatedly requesting distinct writes. Keep host approval enabled. There is no remote listener, automatic repair or functional sandbox. The host OS can differ from the Linux x86-64 output target.

## Test record

Linux x86-64, Python 3.12, MCP Python SDK 1.29.0, Codex CLI 0.172.0-alpha.2. Four test groups passed. Each of four generated host profiles launched a separate server via the SDK, initialized, listed tools, fetched the contract, rejected malformed manifests and wrong digests, saved a byte-identical 6,144-byte PZ-002 and refused overwrite. The CLI also verified both calculator digests against repository SHA256SUMS. The SDK emitted a Pydantic settings warning about lifespan on stderr. Existing binaries are transport fixtures. No fresh app generation or live hosted-model performance was measured.

[Codex MCP](https://developers.openai.com/codex/mcp/) · [Claude Desktop stdio](https://py.sdk.modelcontextprotocol.io/get-started/real-host/)
