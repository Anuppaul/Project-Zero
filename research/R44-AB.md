# R44-AB · Redirects and conditional requests in Zero Browser v28

[Application guide](../os44ab/README.md) · [Signed package](../os44ab/browser.pzapp) · [Checksums](../os44ab/SHA256SUMS) · [Receipt verifier](../os44ab/evidence44ab.py) · [Previous milestone](R44-AA.md)

The baseline was commit `8b723d29752a0d0a056b6f18cf2dfd92b48385fe`. The application contains hand-authored x86-64 instruction bytes. External Python tooling places those bytes, resolves relative offsets, signs the package, drives QEMU and checks observations. There is no compiler, assembler or host browser in the guest execution path.

## What happened in the VM

The new tests use QEMU TCG with OVMF, swtpm 2.0 through TPM TIS, and a controlled TLS 1.3 peer. They install separate signed builds with a disposable issuer. The public package keeps the managed transport. The test harness inspects request bytes, waits for callback results in the guest display list and checks the displayed frame against the virtual display memory. Each trial checks cleanup, media and TPM state.

### Seven Fetch operations, five API requests

[Guest screen](../os44ab/reuse.png) · [Test page](../os44ab/reuse44ab.py) · [TLS peer observations](../os44ab/reuse.log)

| URL path | Fetch calls | API requests | What the page received |
|---|---:|---:|---|
| /clock | 2 | 1 | The second read reused Fresh within max-age. |
| /dock | 3 | 2 | The second read sent both validators. A 304 changed the freshness policy. The page saw status 200 and the third read reused Jetty. |
| /market | 2 | 2 | The first response supplied no-store and an ETag. The second request omitted validators and returned New. |

There was also one initial GET for the page. The TLS peer saw one If-None-Match with the quoted value Dock-A and one If-Modified-Since carrying the supplied GMT date. Both were on the second request to /dock. The counts describe this fixture only.

### Redirects and POST behavior

[Guest screen](../os44ab/routing.png) · [Redirect chain](../os44ab/routing44ab.py) · [Request checks](../os44ab/routing.log)

The GET chain followed a 301 to a sibling path, then a 302 to an absolute HTTPS URL on the original host. The page displayed Arrival. A POST followed a 303 as a GET with no body. The XHR POST went through 307 and 308 with the same six bytes at all three destinations. The final callback displayed 201 Saved. Two attempts to change authority were refused before sending another request.

[XHR change screen](../os44ab/change.png) · [Mutation test](../os44ab/change44ab.py) · [Wire and frame checks](../os44ab/change.log)

Two XHR reads displayed West and 200 West from one initial GET. The next action sent the four bytes East by POST. The final GET omitted stale validators and returned East. The server observed exactly GET, POST, GET on the resource, in that order.

### Independent reference

[Chromium replay](../os44ab/reference44ab.py) · [Raw reference observations](../os44ab/reference.log)

Chromium 158.0.8127.0 ran the same three scripts over loopback HTTP with the test authorities rewritten to two local ports. The four cache values, five routing values and four mutation values matched the guest. Both clients sent the two validators on /dock. Chromium contacted the other port for both foreign destinations before the scripts reported denial. Zero Browser stopped before dispatch. Matching displayed values do not imply equivalent network behavior.

## Native implementation

- The [reader](../os44ab/reader44ab.py) frames the intermediate response. The [network pump](../os44ab/pump44ab.py) passes a completed job to the [policy routines](../os44ab/policy44ab.py). Each active lane has its own redirect count, method, candidate body offset and validation state.
- Each page can allocate an eight-entry directory in 2,816 bytes of its existing document arena. An entry keys the path including the query and refers to a retained immutable response. The monotonic clock starts freshness at dispatch. Invalidating the generation prevents an older in-flight GET from restoring state after a mutation. The directory is cleared on document replacement.
- [Request construction](../os44ab/site44ab.py) adds validated printable field values to the HTTP request before TLS. A qualifying 304 uses the earlier body and status line, keeps the original representation length and adopts supplied response fields. [Packing](../os44ab/envelope44ab.py) creates a new record so earlier JavaScript references stay stable.
- Cookie activity and POST invalidate entries conservatively. Any occupied cookie row bypasses lookup. Native file delivery, streaming sinks and preflight do not follow these redirects. The document retains its original network and file authorities.

### Boundaries, timing and corrections

The [native probes](../os44ab/cachecheck.log) check the expiry tick, replacement, an inconsistent ETag, nine exclusion cases, eviction, independent validators, no-store on 304, generation invalidation, malformed targets, method transitions and the eight-hop limit. The [framing probes](../os44ab/checked.log) feed codes 200 through 599 one byte at a time. The host measured a median **487.8 ns** per fresh lookup over 21 batches of 1,000 operations, including a Python slot reset and the host call boundary. It excludes TLS, guest scheduling and rendering. The [script comparison](../os44ab/interop.log) recorded 224 matches. Concurrent VM load limits timing comparisons.

An early installation check still expected package version 27. Updating the test to require version 28 fixed the mismatch. The first redirect probe exposed a field cursor pointing at the previous line ending. The corrected scanner measures Location against its own line ending. The final VM runs used the corrected image. A Chromium replay initially timed out waiting for network idle. The reference now waits for the actual page results and checks all values and request counts.

### Navigation retry

The first interactive guest run failed the Back history position assertion during the three-step return. The last observed peer request was for /atlas.css. The harness had already verified toolbar and keyboard Back, Forward and Reload. A [fresh VM run](../os44ab/interactive.log) with unchanged application bytes passed the original assertions, including restoring scroll position, discarding forward history on a new branch and keyboard form submission. The cause of the first failure remains unresolved. The retained successful receipt demonstrates that path on retry. It does not establish repeatability.

## Release and qualification

The package is **142,296 bytes**, up 1,701 bytes from v27. SHA-256 is `c1e5379ff293fb6881c6f6ddffb39489800db7ae1f96a7cb3ff83b5377655c82`. The [native decoder](../os44ab/packet.log) reproduced 151,368 bytes including 15 alignment bytes, with SHA-256 `c703cc4469072003ed49bdd6b2d75e707a583f8d86153fe1338ac387f192200a`. The [interpreter](../os44ab/js.log) occupies 85,827 bytes. The guest maps 37 executable pages, split after the first 16.

The [receipt verifier](../os44ab/evidence44ab.py) checked **43 VM scenarios** including the successful navigation retry. Five used the distributed package, 36 used individually signed private fixtures and two covered [media damage](../os44ab/integrity.log) and [installed code readback](../os44ab/readback.log). All 57 captured 1280 × 960 frames matched their decoded RGB hashes. The checks include a [1 MiB streamed document](../os44ab/large.log) and a separate [maximum slot trial](../os44ab/ceiling.log) with 2,048 live records.

The [distributed build](../os44ab/verify.log) opened CERN, followed the first website link, read the HTTPBin article, searched for Saturn on Brave and displayed the link confirmation. The [pressure run](../os44ab/surge.log) held 16 replies and admitted a waiting seventeenth request after capacity reopened. The [upload](../os44ab/transfer.log) verified 1,048,576 bytes against the expected SHA-256. The [profile test](../os44ab/profile.log) recovered 18 localStorage values and two cookies across reboot, and used the older valid storage bank after damage.

The [Chromium tree matrix](../os44ab/chromium.log) matched 52 of 52 fragments and 324 of 324 crossed tags. The [strict html5lib comparison](../os44ab/matrix.log) returned a nonzero result with 51 of 52 and 303 of 324 respectively. The 22 difference records match the v27 records exactly and remain open.

The new behavior applies to a bounded subset of buffered Fetch and XHR. See the [eligibility rules](../os44ab/README.md). Top-level pages and dependent assets keep their earlier HTTP 200 profile. Full relative URL resolution, general cross-origin redirects, cache persistence, full HTTP age and directive processing and unrestricted site compatibility remain open. This evidence does not qualify hardware, KVM performance or long-term endurance.
