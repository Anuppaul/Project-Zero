# R22-Q — authenticated independent anchor transport (lab)

[Report](../research/R22-Q.md) · [Plan](PLAN.md) · [Checks](run/verify.txt)

Native Linux x86-64 connected-stream client and single-transaction authority worker. Existing libsodium.so.23/glibc used for Ed25519 sign/verify. Python generates reproducible PUBLIC TEST authorizations and supplies the lab response key through stdin; it never implements the native state transition or the client verification. No real secret is published.

```sh
bash r22q/verify.sh
python3 r22q/bench.py
```

The test harness demonstrates connected Unix stream pairs, not a listening server or deployed network service. The caller must supply a connected stream FD (>=3), and the authority process has an independently provisioned private state directory FD.

## CLI

- `authority SOCKET_FD ROOT_FD a|b`: stdin must deliver exactly 64 bytes of the matching libsodium private response key (seed+public test key in the harness), followed by EOF. The configured public half must match the pinned response key. Exactly one request on the connected stream, client half-closes write; signed response then authority half-closes. Exit 0 delivered response (including protocol conflict/empty), 1 malformed CLI, 4 framing/authentication/state/IO/lock failure (no successful response; commit may already have happened). SIGPIPE or SIGALRM may terminate a disconnected/stalled process.
- `client SOCKET_FD a|b q|a`: query constructs an all-zero query body; advance consumes exactly one 6,663-byte authorization ticket from stdin followed by EOF. Each request generates 32 fresh nonce bytes via kernel getrandom. The client authenticates the entire response against pinned key, expected deployment ID and nonce, verifies nested R22-O record before output, and on successful advance checks it is exactly the submitted record. Exit 0 verified record on stdout, 2 verified empty state (no output), 3 verified conflict with current authenticated record on stdout, 4 invalid input/response or I/O (no verified output), 1 malformed CLI; SIGALRM/SIGPIPE as above. On uncertain acknowledgement query on a fresh connection; do not blindly replay. A verified conflict record is not an OK acknowledgement.
- Five-second process-level absolute deadline after setup; inherited SIGALRM ignore/mask reset. No automatic retries. One connection per request.

## Wire ABI (little endian)

Request and response are both exactly 6,695 bytes. Request:

| Offset | Length | Field |
|---:|---:|---|
| 0 | 8 | PZANCQ01 |
| 8 | 16 | PZ-DEPLOYMENT-A! or PZ-DEPLOYMENT-B! |
| 24 | 8 | Operation: 0 query, 1 advance |
| 32 | 6,567 | R22-O signed record; all zero for query |
| 6,599 | 64 | Deployment authorization signature over preceding 6,599 bytes; zero for query |
| 6,663 | 32 | Fresh client nonce |

Response:

| Offset | Length | Field |
|---:|---:|---|
| 0 | 8 | PZANCR01 |
| 8 | 16 | Exact deployment |
| 24 | 32 | Exact client nonce |
| 56 | 8 | 0 success/current, 1 conflict/current, 2 empty |
| 64 | 6,567 | Exact current signed record, zero when empty |
| 6,631 | 64 | Authority signature over preceding 6,631 bytes |

Authority stores exactly the 6,663-byte signed advance prefix (not the nonce). Validates authorization key and nested transition/release signatures; authenticates stored record and deployment, compares exactly next sequence and previous minor under exclusive lock. Atomic stage write/fsync/verify/full compare/rename and directory sync before response signing. Absent state only accepts sequence one. Conflict for empty state returns empty status. Query does not change state. Diagnostic authority-before stops after stage sync before validation/rename; authority-after stops after anchor directory sync before signing response.

## Boundaries

Authority signature authenticates current response and binds challenge/deployment. Advance authorization binds deployment and record, not nonce (a legitimately signed transition is a bearer authorization; forwarding it can cause its one eligible advance). Query is unauthenticated on the client side; no confidentiality or client identity ACL in this lab. Fixed two named deployments, pinned public test keys (not production), trusted authority root/worker/config; restoration of authority state or key compromise still defeats freshness. No hardware/remote host attestation or physical power-loss claims. The native client returns verified record bytes; integration with R22-P native cache installation and consumer loader is the next milestone, not yet provided.
