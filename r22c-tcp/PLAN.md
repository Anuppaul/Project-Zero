# R22-C frozen plan (before byte edits)

Parent main `5cba07085ee022dbdc829197e383410246fd7f00`
(R22-B). R18/R19 lab work exists; physical gate is still open.

Hypothesis: a strict versioned request/response envelope and exact IPv4
peer-address check can preserve R22-B's bounded one-shot digest behavior
with a small static executable overhead. This is a local untrusted-peer
protocol, not a cryptographic identity/authentication mechanism.

- Request: 8 bytes `PZTX 01 01 00 00`, BE32 length, 0..4096 bytes, EOF.
- Response: 8 bytes `PZTX 01 02 00 00`, BE32 length, BE64 FNV-1a, EOF.
- Client stdout remains the 12-byte digest record, server READY unchanged.
- Unknown magic/version/type/reserved fields, malformed lengths, truncation,
  trailing data and legacy peers are rejected, without auto-negotiation.
- Both endpoints require kernel-reported AF_INET sockaddr length 16 and
  exact address 127.0.0.1; server rejects even 127.0.0.2. No claiming
  same-host identity or trusting the peer's data. No remote mode.
- Shared one-second R22-B absolute network deadline retained.

Acceptance: independent Python oracle, mutation/truncation/oversize/tail
cases, real source-alias rejection, old/new mismatch both directions,
direct peer helper negative checks (non-socket, AF_UNIX, unconnected),
deadline and cross-implementation tests. Compare optimized dynamic and
static C with identical policy; include older R22-B only as a weaker
semantics cost reference. Two 32-round balanced four-build/four-fixture
runs, verified stdout/status, startup/exchange/end-to-end and child CPU,
blocked server RSS/PSS/shared mappings, file sizes and hashes. Record
all losses. No speed threshold is a correctness gate. No physical
hardware, remote authentication, production or OS acceptance implied.
