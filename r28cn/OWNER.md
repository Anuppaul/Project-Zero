# Owner handoff (isolated acceptance, not production)

From the verified repository root, use only a new private workspace under the project directory. Do not use a production, authority, or existing application directory. Verify source and exact bootstrap digest against trusted upstream manifest before execution. The following is a local owner verification rehearsal; it installs but does not invoke any data-plane writer or touch existing data.

```bash
set -euo pipefail
umask 077
(cd r28cn && sha256sum -c SHA256SUMS)
BOOT="$PWD/r28cn/dbes-compatible-release-bootstrap"
RUN="$(mktemp -d "$PWD/.owner-cn.XXXXXXXX")"
mkdir -m 700 "$RUN/control" "$RUN/runtime"
(
  exec 3<"$RUN/control"
  "$BOOT" install
  "$BOOT" verify
)
M="$RUN/control/control.ready/dbes-lifetime-release-manager"
(
  exec 3<"$RUN/runtime"
  "$M" install
  "$M" verify-disabled
)
(
  exec 3<"$RUN/control" 4<"$RUN/runtime"
  "$BOOT" handoff-disabled
) | cat > "$RUN/handoff-disabled.bin"
python3 -B r28cn/decode_handoff.py "$RUN/handoff-disabled.bin"
```

Disabled handoff result is expected: report state disabled, scope flags zero, exactly seven pinned members, production NOT_ACCEPTED. Because this is a freshly created private runtime with no launches, after independently verifying quiescence the owner may rehearse activate and rollback:

```bash
(
  exec 3<"$RUN/runtime"
  "$M" activate owner-verified-quiescent
  "$M" verify-active
)
(
  exec 3<"$RUN/control" 4<"$RUN/runtime"
  "$BOOT" handoff-active
) | cat > "$RUN/handoff-active.bin"
python3 -B r28cn/decode_handoff.py "$RUN/handoff-active.bin"
(
  exec 3<"$RUN/runtime"
  "$M" rollback owner-verified-quiescent
)
(
  exec 3<"$RUN/control" 4<"$RUN/runtime"
  "$BOOT" handoff-disabled
) | cat > "$RUN/handoff-rollback.bin"
python3 -B r28cn/decode_handoff.py "$RUN/handoff-rollback.bin"
```

For a full isolated lab replay: `./r28cn/verify.sh` (uses external Python test tooling and user/network namespace; if unsupported, report BLOCKED, do not bypass host protections). Strict mode `./r28cn/verify.sh --require-external` intentionally returns 3 after passing lab tests. Native report records are not proof of physical owner acceptance, desktop accessibility, production key/signature authority, physical power-loss resilience or all user-data directory quiescence. Keep report files private (directory identifiers/UID); send only necessary status or redacted evidence when requested. No system install, no sudo, no automatic owner acknowledgement against existing runtime.
