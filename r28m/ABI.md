# R28-M · Optional host verified dispatch ABI

R28-M is a trusted, external Python host adapter overlay (not DBES native runtime). It preserves the R28-J/R28-K authoring operation contract, adds a required `--control` directory and optional `--dispatcher` path (default sibling repository R28-L binary). The selected dispatcher must match the exact 25,357 B R28-L SHA-256 `972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749`. Config is set before serving; concurrent reconfiguration is unsupported.

## CLI / MCP

```sh
python3 -B r28m/author.py --control "$control" --parent "$managed" --anchor "$anchor" --version 2 contract
python3 -B r28m/author.py --control "$control" --parent "$managed" --anchor "$anchor" --version 2 build request.pzs
python3 -B r28m/server.py --control "$control" --parent "$managed" --anchor "$anchor" --out "$output"
```

Control, managed parent, anchor and output must be distinct, disjoint, owned 0700 directories, with R28-K final control install and signed R28-H active 1.1 payload. See [R28-L ABI](../r28l/ABI.md) and [R28-J ABI](../r28j/ABI.md). For a standalone copy specify the path to the trusted detached dispatcher with `--dispatcher`. No installed host script is imported/executed by R28-M; all five frozen native control tools and their upstream ABIs remain unchanged.

CLI subcommands: contract, build, validate, repair, save. Existing input flags, size limits, native error framing, JSON operation responses and CLI exit 0/2 remain. MCP exposes exactly ten `pz_author[_v2]_{contract,build,validate,repair,save}` tools with unchanged request parameters.

Success receipts retain previous state hash, generation, snapshot hash, keyring generation and anchor sequence. Added `control_manifest_sha256` and `dispatcher_sha256` bind the exact selected control manifest and trusted dispatcher pin. These are local trusted host receipts, not independently signed response certificates. Candidate code never executes.

## Transaction

1. Open separate CLOEXEC control parent/root, managed parent and anchor directory descriptions; require owned 0700 and no exact aliases. Acquire cooperative nonblocking shared locks on all four. Native dispatcher verifies full pairwise disjointness/ancestry before delegating.
2. Read fixed dispatcher without following symlink; compare before/after file metadata, length and SHA-256. Copy bytes into executable memfd, chmod 0500, require all six seals. One sealed dispatcher per logical operation. An external fixed Python FD-mapping helper (not a shell or code generator) uses descriptor-based execve with empty environment.
3. Dispatch author-authority-snapshot (712 bytes) and open/lock the active release root matching the signed state identity. Host retains five shared locks through logical operation. Each delegated call supplies control FD3, managed FD4, anchor FD5, optional output FD6; native dispatcher freshly validates the entire control tree then seals the selected native tool. Check control/active root name and directory inode before and after each native subcall. No direct fallback to R28-J.
4. Build/inspect/patch/receive remain native. For save, require native check-output and receive into private descriptor-relative temporary directory, check exact data/metadata, re-verify control via sealed dispatcher just before exclusive hardlink publication. No-replace mode 0600. Clean temporary residue on normal success/refusal; no physical crash-durability guarantee. Every exit closes host locks/memfd and resets context.
5. Optional host transactions are concurrent readers; control installation writers and active-authority writers conflict until operation completion. This is cooperative locking, not a hardened same-UID sandbox. A malicious local process can ignore advisory locks and mutate after final verification. Installed control bytes are publicly digest-pinned, not separately signed; host source/interpreter and OS remain trusted. No production key custody, hostile namespace or coordinated rollback guarantee.
