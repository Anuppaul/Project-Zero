# R28-AB — Acceptance consolidation and external owner protocol

No additional production runtime or packaging. The previous 23 dispositions
are preserved; four explicit supervision/publication/receipt/authenticated
ledger dispositions added. The 27-gate [inventory](gate-audit.json) is not a
completion percentage. The published external review tools use Python only
for test/verification/evidence collection; the actual application remains
literal-native R28-AA with no interpreter.

- [Owner protocol](OWNER-PROTOCOL.md)
- [Packet ABI/trust limits](PACKET.md)
- [Audit/intake checks](audit-tests.txt), [actual native descriptor bridge](owner-tests.txt),
  [observed blocked preflight](physical-preflight.json)
- [Source pins](SOURCE-SHA256SUMS), [artifact pins](SHA256SUMS)

Run `./r28ab/verify.sh --new-only` or `./r28ab/verify.sh` (prior full replay).
`--require-production` deliberately returns 3 after supported checks.
`python3 -B r28ab/audit.py --out ./fresh-audit.json --require-production`
also returns 3. No external access invoked automatically; no gate silently
promoted. A separate owner-authorized actual host run is the next step.
