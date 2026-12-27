# R28-AC owner collector correction (R28-AC-FIX-1)

External verification tooling only, no new native instructions, app version,
runtime or release. The original pinned R28-AB/AC and all R28-AA native
artifacts remain unchanged. R28-AC external acceptance remains BLOCKED.

Owner's actual Ubuntu 26.04 Wayland/XWayland observations exposed an external
collector bug: xauth formats fields with multiple spaces, while the old
regular expression required exactly one separator before the hex cookie.
The reported two records had one normalized valid cookie. The corrected
parser splits whitespace, normalizes hex to raw bytes, accepts duplicates for
the same cookie, rejects malformed MIT entries, empty or ambiguous keys,
and uses only `xauth list "$DISPLAY"` for an already authorized local X11
filesystem socket. No authentication secret logged or returned in reports.
Remote display, missing socket/key and permissions remain fail-closed; no
permission changes or policy bypass.

The revised collector preserves the exact R28-AA expected receipts, provides
a stage for preflight, binary verification, local authorization, connect,
native workflow, receipt validation and completion, and distinguishes
valid receipt integrity from exact expected report mismatch. It retains
bounded decoded numeric report observations and whole-receipt digest on
mismatch but does not add a passing receipt hash. Both exact receipts
required for SELF_ATTESTED_RECEIPTS_PASS; no independent external gate
promotion. Profile receipt checks CSV structure, not the counter values;
the summary checks the expected aggregate, not every individual click.
No physical GUI screenshot or second actual pair of receipts was received;
reason for the owner's mismatched values is not established.

## Reproduction

`./r28ac-fix/verify.sh` (local correction tests and R28-AC diagnostic replay)
or `--new-only` (only correction tests). `--require-external` deliberately
returns 3; cloud private TCP Xorg is not actual physical XWayland.

Optional, if an owner chooses to retry later from the dedicated physical
Project Zero checkout:
```sh
umask 077
RUN="$PWD/owner-acceptance-$(date +%Y%m%d-%H%M%S)"
mkdir -m 700 "$RUN"
python3 -B r28ac-fix/owner_desktop.py --packet "$RUN/desktop-packet" --interactive --witness-physical
cat "$RUN/desktop-packet/desktop.json"
```
The owner decides whether to submit sanitized evidence through the separate
R28-AB protocol. No automatic owner test, upload or promotion from here.

[Parser and diagnostic groups](parser-tests.txt) · [actual private Xorg tests](xorg-tests.txt) ·
[Owner-reported observation](OWNER-OBSERVATION.md).
