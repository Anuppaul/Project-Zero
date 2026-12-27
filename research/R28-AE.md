# R28-AE — fail-closed receipt sessions

Bounded cloud-verified native candidate. R28-AC external acceptance remains
blocked. Existing v7 and v1 receipt semantics and every frozen release remain
unchanged.

A targeted restrictive seccomp filter denying the actual 21-byte stdout splice
request reproduced a contract limitation of v1: after an unsuccessful export,
the producer may close successfully and both exact consumers return an empty,
integrity-valid receipt. V1 explicitly did not claim every click succeeded.
R28-AE provides a distinct stricter session policy rather than rewriting its
historical evidence.

| Candidate | Bytes | SHA-256 |
|---|---:|---|
| strict-v8 | 12,365 | e82e0a5b663296f2a4ae889084765e245737ca9353e79f350ab758571d02dc57 |
| receipt-v2 | 22,853 | 2a4d9f2e1226c602469d7c58abd122c29697037d182dae6411fd836ba18557d1 |
| inspect-v2 | 2,053 | 7ad3857e9408b559f4a512651e34128e44a2c02517f4280cfe96d161bde076e1 |

The literal native producer now makes zero or partial export failure permanent
for the session and returns 6 on normal close. The display asks for restart and
no later export can clear the latch. Explicit clean empty sessions remain
allowed. The sealed publisher's existing exact raw child status gate now
refuses these failed sessions; v2 receipt/inspector use new magic/version and
producer identity, retaining unchanged consumers, component catalog and
publication/recovery mechanism. No old receipt is reinterpreted as v2.

| Evidence | Groups |
|---|---:|
| Sealed synthetic display workflows, real sink faults, mutation/domain inspection | 21 |
| Actual private Xorg success/failure, mixed mouse/keyboard, Close/Escape | 4 |
| Exact installed native MCP build, validation, explicit save, duplicate refusal | 14 |
| Total | 39 |

The test-only split-request native producer and publisher use actual 7-byte and
14-byte requests with the latter selectively denied. The probe domain is
PZWRCT02 and strict v2 inspector refuses it. No fabricated positive syscall
result, no natural unmodified short-return proof, no physical desktop witness,
no production release or new external gate. The earlier 2,993 acceptance
baseline is unchanged; the 39 groups are separate candidate evidence. No
compiler or assembler. Native runtime contains no Python or newly introduced
runtime dependencies. Previous R28-AD replay is required by default.

[ABI](../r28ae/ABI.md) · [README](../r28ae/README.md) ·
[Sink and receipt tests](../r28ae/tests.txt) · [Actual Xorg](../r28ae/xorg.txt) ·
[Installed author](../r28ae/author.txt) · [Replay](../r28ae/verify.sh).
