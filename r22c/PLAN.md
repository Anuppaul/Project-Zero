# R22-C — versioned local protocol and kernel peer identity
Frozen reference: R22-B (TCP v1-less frames, 1s absolute deadline). Root
cause: unversioned framing cannot reject incompatible peers explicitly;
loopback IP does not establish user/process identity.
New separately named binaries use Linux abstract AF_UNIX stream sockets
and mutual SO_PEERCRED verification before protocol I/O. Same effective UID
and positive kernel peer PID required; optional caller-pinned PID must match.
This trusts same-UID peers by design unless pinned; PID reuse, fd passing,
namespace translation, hostile same-UID processes and privileged attackers
remain limitations. No TLS, remote network or production security claim.
A strict 12-byte header: PZ22 magic, major=1, kind (request=1/response=2),
two zero reserved bytes, BE u32 original input length (0..4096); request
body raw, response body 8-byte BE FNV-1a-64. Half-close/EOF mandatory,
no legacy fallback, no extra bytes. CLI output remains BE length+digest.
One-shot 1s absolute deadline including peer authentication; stdin/stdout
outside network budget. Numeric endpoint ID 1024..65535; optional positive
peer PID argument. Legacy TCP endpoints remain separately available.
Acceptance: independent Python Unix peers, exhaustive header mutations,
length/truncation/tail, actual wrong live PID rejection both sides before
application I/O, equal UID allowed, compare wrong UID policy decision using
test-only native fixture if cross-UID environment unavailable, deadline
and legacy isolation, deterministic reconstruction, matched optimized
dynamic/static C with same protocol and trust. Record limitations honestly.

Amendment after first native listener smoke: socket(AF_UNIX) denied by lab
policy, but socketpair(AF_UNIX) succeeds. Keep abstract mode code for a
future supported host; add explicit --fd FD [PID] mode consuming an inherited
already connected Unix stream from a trusted broker. SO_PEERCRED describes
connection-time/creation credentials, not current fd holder; no privilege
or identity claims beyond that. Verify socket domain/type and peer creds
before application bytes, including wrong pin rejection. Run same fd-mode
C baselines. Do not claim abstract listener acceptance until independently run.
