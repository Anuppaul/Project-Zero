# Owner-run external acceptance protocol

Baseline is the immutable R28-AA commit
`8263835d14701b5e2b4f1624e0acd4d24b8d4bb6`; use a trusted checkout including
this R28-AB milestone. Before any run verify `sha256sum -c r28ab/SOURCE-SHA256SUMS`
and `(cd r28ab && sha256sum -c SHA256SUMS)`. Work only in fresh private
directories under the dedicated Project Zero workspace (not HOME, a production
installation, or existing release authority). No elevated permissions, sandbox
bypass, dependency replacement, actual production key, or credential export.
If a prerequisite is unavailable, record BLOCKED, not PASS. A physical witness
is a human assertion, not software-detected hardware.

## 1. Record a challenge and review packet

Example, from repository root:

```sh
umask 077
mkdir -m 700 owner-acceptance
python3 -B r28ab/packet.py challenge physical-desktop owner-acceptance/desktop-challenge.json
python3 -B r28ab/owner_desktop.py --packet owner-acceptance/desktop-packet --interactive --witness-physical
```

Only if the second command exits 0 and the owner really observed physical
hardware, verify/redact the three output files, then:

```sh
python3 -B r28ab/packet.py manifest owner-acceptance/desktop-challenge.json owner-acceptance/desktop-packet PASS_CANDIDATE
python3 -B r28ab/packet.py verify owner-acceptance/desktop-challenge.json owner-acceptance/desktop-packet --require-acceptance
```

The last command deliberately exits 3 even for verified integrity:
independent review is required. The reviewer retains the original challenge
separately, compares the packet, checks independent provenance and documents
an explicit review. No automatic promotion. A random challenge ID binds a
manifest to a request but is not a trusted timestamp or replay-prevention
database. Same challenge can be presented again; reviewer must track it.
For BLOCKED/FAIL, create a separate private packet containing only
`reason.txt` (sanitized observation and missing prerequisite) and use
`manifest ... BLOCKED` or `FAIL`; retain original local evidence separately.
Never modify a receipt to make it pass. No raw secrets, Xauthority, auth
cookies, CODEX_HOME, private provider transcripts, identifiers or keys.
Only the exact fixed role files and manifest are admitted; no upload occurs.

## 2. Physical Ubuntu 26.04 x86-64 desktop

Use actual 4 KiB target machine, already authorized local X11 session and
normal user-owned filesystem, not the lab TCP Xorg or a VM. The collector
checks OS/arch/page size, local DISPLAY and unique local authorized MIT cookie;
it refuses remote, missing or ambiguous auth. It launches only pinned native
publisher through borrowed fd3 with cookie on stdin, fd4 private evidence
directory; no xhost changes, no credential printed, no alternate transport.
It tests two actual interactive workflows using exact report receipts; follow
its printed instructions for each. A successful exit is
SELF_ATTESTED_RECEIPTS_PASS only. No physical, WM, or AT-SPI claim automatically.

Record independently observed physical hardware, OS/kernel and desktop
session type (sanitized, no unique machine ID). Independently repeat keyboard
only (Tab/Shift+Tab, Enter/Space, Escape), visible focus, focus loss/return,
resize, actual WM close without extra export, and AT-SPI with actual assistive
technology. Document each result, which portions are inaccessible, and
required remediation. Do not equate core X11 keyboard events with AT-SPI
support. Accessibility packet: `accessibility.txt`, `desktop.json` (copy only
the sanitized collector report, no private display data).

## 3. Actual local filesystem Unix Xorg gate

On an authorized host with required user/mount/network namespace, Xorg,
Xlib and OS capabilities (no privileged workaround), preserve the frozen
test's report. From repository root:

```sh
mkdir -m 700 owner-acceptance/local-run
python3 -B r28u/test.py "$PWD/owner-acceptance/local-run/work" "$PWD/owner-acceptance/local-run/report"
```

Check `report/local-gate.json`: both actual_local_Xorg and
filesystem_path_peer must be PASS and milestone_complete true. Exact
23 local Xorg and 9 path group labels are required. In a new private
packet copy only `local-gate.json`, `local.txt`, `path.txt`; use gate
actual-local-display-path. This is a local Xorg namespace test separate
from physical desktop; no screenshot or private host data required.
If the environment denies AF_UNIX or private mount, leave gate BLOCKED.

## 4. Actual Codex and hosted model

Use fresh public-lab fixture:

```sh
python3 -B r28r/lab_setup.py "$PWD/owner-acceptance/lab"
python3 -B r28r/codex-client.py --fixture "$PWD/owner-acceptance/lab" --work "$PWD/owner-acceptance/codex-run" --report "$PWD/owner-acceptance/codex.json" --require-thread
```

Only actual read-only thread and both generations' contract/build/validate/
repair/no implicit save/explicit save/duplicate refusal count. Discovery
alone is not a thread. Do not bypass bwrap. Packet gate codex-thread with
`codex.json`. For hosted-model use the separately issued challenge and
workflow in [R28-R HOSTED-CHALLENGE](../r28r/HOSTED-CHALLENGE.md). Submit
`hosted.json` from exact independent native replay (including isolated known
safe execution PASS) and sanitized `provider-review.txt` (actual provider
and model, evidence of tool invocation and artifact origin, reviewer
observation). Labeled synthetic receipt refused; removing the label is not
proof, and native receipt retains provider_provenance UNVERIFIED.
No false token or timing metrics.

## 5. Dependency and production review

Run `python3 -B r28r/dependencies.py owner-acceptance/lab owner-acceptance/dependency.json`
in the same fresh lab, not in production. Compare installed RECORD entries to
independently obtained pinned wheel hashes in a separate authorized clean
environment. Frozen R28-R records one mismatch; don't change managed files.
Document discrepancy and review; dependency-record requires zero current
issues, hashed count equal verified count, and `wheel-review.txt` independent
source evidence. For dependency-footprint use `dependency.json` and
`resource-review.txt`: measure RSS/PSS/peak and process maps with workload,
sampling and blocked observations; unknown is not zero.

| Gate | Required review evidence (manual domain review, not automatic) |
| --- | --- |
| legal-vulnerability | sbom.json (exact versions/components, native/optional scope); legal-review.txt licenses and obligations; security-review.txt actual dated advisory/database findings and remediation |
| production-signing | key-policy.txt approved offline trust-root provisioning, custody, revocation, freshness; signature-review.txt independent review of authorized production signature and transition; never private keys |
| runtime-security | security-review.txt threat model, authorized isolation, descriptor/file races, recovery and residual risk; no exploit of actual users/systems |
| physical-durability | durability-review.txt on disposable test image/device only, authorized power-loss methodology and independently observed before/after file/directory durability, exact checksums, no production disk or unsafe power instructions |
| authenticated-evidence-ledger | trust-policy.txt owner-approved independent trust root and authorized reviewer/freshness/revocation policy; review-record.txt verified authenticated evidence and immutable sequence, neither delivered by this milestone |
| search-characterization | search-review.txt repeated physical latency/CPU and measured workload |
| native-export-sinks | sink-review.txt actual kernel-induced short transfer observation if feasible; separate from synthetic helper inputs; no arbitrary file/device output |
| final-fair-comparison | comparison-review.txt only after functional release, matched baseline/workload, reuse/resource/generation instrumentation; deferred |

The packet validator for these roles only verifies bytes and basic format;
reviewers must assess authenticity, completeness, scope, method and truth.
No new release runtime or production key is involved. Only after externally
reviewed evidence closes all required DBES gates may the owner authorize
production acceptance and separately scope the original binary-authored OS.
