# R28-BS-B — Local synthetic claim-verification matrix

Status: actual bounded behavioral evidence; fresh candidate scan blocked.


Deeper independent behavioral evidence for the PyJWT historical advisory lacking a fixed event (GHSA-gvp8-978c-rx2q / PYSEC-2026-4146). No fresh external advisory query, upstream fix declaration or deployment.

The matrix exercises four local parse and four verification entry points (module/instance decode/decode_complete) across six invalid claim classes plus wrong signing key. All tokens and keys are synthetic local fixtures; verification is run in a fresh user/network namespace, not a full filesystem isolation boundary. Valid claims are accepted under the explicit fresh strict path for every case. Exact 112-case matrix per version:

| Observation | Baseline 2.13.0 | Candidate 2.15.0 |
|---|---:|---:|
| Caller options unchanged after diagnostic unverified parse | 0/112 | 112/112 |
| Invalid token refused in diagnostic reuse path | 16/112 | 112/112 |
| Invalid token refused with fresh explicit strict options | 112/112 | 112/112 |

The baseline reuse path refused all 16 wrong-signature cases but did not refuse 96 invalid-claim cases. The candidate refused all 112 on the same paths. This is narrow empirical regression coverage, not proof of all claims, all JWT modes/algorithms, upstream resolution or absence of other vulnerabilities. Fresh explicit verification options and no unverified parse in a verification path remain the defensive pattern. The unchanged optional stdio workflow is independently covered by BR; HTTP/OAuth modes are not certified here.

Actual tests were re-run in a newly materialized private candidate venv using the pinned BR wheels and verified member copies. Native runtime and frozen release unchanged. New candidate OSV query still awaits explicit approval. Strict gate exit 3.

Offline: `./r28bs-b/verify.sh --new-only`. Actual network-isolated local replay: `./r28bs-b/verify.sh --new-only --wheels /path/to/wheels --certifi /path/to/pinned-certifi.whl`.

See [offline and actual replay](../r28bs-b/README.md).
