# R44-AA · HTTP results in Zero Browser v27

[Application and reproduction steps](../os44aa/README.md) · [XHR screen](../os44aa/status.png) · [Fetch screen](../os44aa/outcome.png) · [Rejected submission](../os44aa/rejected.png) · [R44-Z](R44-Z.md)

Baseline commit `c8513feee49c3d925f25fc74b52695e3e4fbc5b7` · [Checksums](../os44aa/SHA256SUMS) · [Receipt verification](../os44aa/evidence44aa.py)

## What changed

A page can distinguish a completed HTTP error response from a transport or permission failure. Previously, the client required a successful status for ordinary API responses and supplied 200 to the application on success. This prevented an XHR handler from using a server's error body. The new [HTTP reader](../os44aa/reader44aa.py) records the three digits in the suspended network lane. The [response record](../os44aa/envelope44aa.py) stores the code, reason phrase offset and nine field offsets in 44 bytes immediately before the length-prefixed body. The bytes live in the document arena. A subsequent request can reuse the lane without overwriting a retained reply.

The [XHR path](../os44aa/xhr44aa.py) publishes status, statusText and getResponseHeader after completion. The [Fetch path](../os44aa/js44aa.py) adds status, statusText, ok and headers.get. The [local await handler](../os44aa/await44aa.py) distinguishes a consumed response from a fresh one. Reading a body preserves metadata and sets bodyUsed on that local. This work covers the current bounded interpreter. General stream locking and propagating consumption to all aliases remain open.

The [network pump](../os44aa/pump44aa.py) keeps separate rules for native file delivery. Completing a POST does not authorize publishing a new FileList when the server rejects the operation. Cross-origin reads also require a successful policy decision. Seven response fields are eligible on permitted foreign replies. ETag and Retry-After are restricted to the original host. Missing, repeated or unlisted fields return null. Set-Cookie remains outside script access.

## Functional evidence

The tests use QEMU TCG, OVMF and swtpm 2.0 with a TPM TIS device. The guest pages below used independently signed builds with a controlled TLS 1.3 peer. The distributed application retains the managed public transport.

| Check | Observation |
|---|---|
| [Seven simultaneous XHRs](../os44aa/status.log) | 201 Created, case-preserved AbC-93, 204 with length zero, a chunked 404 with body Missing, Retry-After 12 on 429, JSON count 37 on 422 and status zero on malformed 6x1. |
| [Retained Fetch values](../os44aa/outcome.log) | After two requests and one text read, the first response still reported 201 Created and true. The second reported false and body Later. A permitted foreign 404 exposed en-GB. The missing CORS grant produced Denied. |
| [XHR controls](../os44aa/xcontrol.log) | HTTP 503 reached the load handler. A queued cancellation produced no HTTP request. |
| [Submit and share](../os44aa/rejected.log) | The server received the complete 98,607-byte multipart message including 98,307 verified file bytes. Its 503 reply stopped the operation. Both selection references were zero and the lane was released. |
| [Signed interpreter](../os44aa/fieldcheck.log) | Ten retained values, 30 status and ok checks, 28 field reads, two reason phrases, numeric concatenation and chained lengths. The probe overwrote the receive window before reading the values. |
| [Wire parser](../os44aa/checked.log) | Each code from 200 through 599 was fed one byte at a time. The parser accepted 395 and refused the five redirect codes. Separate probes cover malformed lines, preflight refusal, zero lengths, 304 with a declared representation length and extra bytes on bodyless responses. |

### Independent comparison

[Chromium 158](../os44aa/outcomecheck.log) ran the same scripts and reply fixtures over two loopback HTTP origins. Only the test origins and matching CORS grant changed. Six XHR values and seven Fetch values matched the guest. The fourteenth case intentionally uses a malformed HTTP status. Chromium reported code 6 to the observer and the page stayed at Waiting. Zero Browser took the error path and displayed 0. This difference is excluded from the 13 matches.

The [offline JavaScript tests](../os44aa/interop.log) matched 224 script results. The same run measured 1,120 host compose-and-interpret calls with a median of 21.07 microseconds and a 95th percentile of 138.76 microseconds. Concurrent VM work affected host load. These timings describe the small test inputs only. The [Chromium tree comparison](../os44aa/chromium.log) matched 52/52 fragments and 324/324 crossed tags. The [html5lib comparison](../os44aa/matrix.log) returned a nonzero strict result with 51/52 fragments and 303/324 crossed tags. The 22 differences remain open.

### Defects found while testing

An early parser change skipped Content-Length handling. The corrected field dispatch recognizes the length before advancing. Initial guest runs also exposed numeric addition in status plus quoted text, unavailable chained text lengths and loss of response identity after await. For the last issue the host probe reproduced a failing read of the second response's ok property only after its body was consumed. The final signed build preserves a distinct consumed tag and the guest completed all seven Fetch outputs. The checks for the release use the final executable size and package receipts.

### Regression runs and retries

The [evidence verifier](../os44aa/evidence44aa.py) checked 40 VM reports. Five used the distributed package, 33 used individually signed private fixtures and two tested damaged media or readback. The [manifest](../os44aa/SHA256SUMS) covers 63 logs and 54 guest screenshots along with the package, tools and application guide. All 54 decoded 1280 × 960 RGB frame digests matched. The [1 MiB upload](../os44aa/transfer.log) matched the expected body SHA-256, and the same page also displayed the health check reply.

The [managed network run](../os44aa/verify.log) used the distributed package. It opened CERN, followed its first website link, read the HTTPBin article, searched for Saturn through Brave and opened the link confirmation page. The [storage regression](../os44aa/profile.log) recovered 18 localStorage keys and two cookies after reboot, cleared the session rows and selected the older valid bank after damage.

- [Network pressure](../os44aa/surge.log) held 16 active replies and 1,536 private RW/NX pages. A seventeenth request started while 15 others remained held. Live network allocation returned to zero. The [recovery run](../os44aa/recovery.log) revoked two pending responses and then checked that a failed sink left an independent request able to complete.
- The [large document](../os44aa/large.log) reached the last heading of a 1 MiB source. The [upper-bound run](../os44aa/ceiling.log) exercised the 78-page slot and a 2,048-record heap. The [media check](../os44aa/integrity.log) and [readback check](../os44aa/readback.log) checked rejection and TPM state.
- A development build stopped after the stylesheet in a direct TLS run. The cause was not isolated. The [final run](../os44aa/direct.log) completed all six requests, verified the images and script, scrolled to the end and returned to the same top frame. It also refused an off-origin resource and an unsupported script MIME type.
- One local selection trial reached the display assertion during capture. The [host test](../os44aa/picked44aa.py) now waits for display readiness before calling the unchanged independent frame verifier. The [rerun](../os44aa/readlist.log) verified the file and change handler without a POST. An external Chromium process crashed during the first JSON comparison. Its [rerun](../os44aa/valuecheck.log) completed 186 comparisons.

## Release identity and limits

The [signed package](../os44aa/browser.pzapp) is 140,595 bytes, 1,629 bytes larger than v26. SHA-256 is `6e642fdb07aea6955599ba9a7f690828d5d1cebbd12a0c88eea2391ee5326259`. The [decoder](../os44aa/packet.log) reproduces 149,337 bytes including 160 bytes of alignment. Expanded SHA-256 is `b4ed33d7a700d59858f434e4703163f54a9c5d40ad8175e1dbcdaba89b50d347`. The guest maps 37 RX pages with a split after page 16. The [interpreter](../os44aa/js.log) occupies 83,796 bytes. Hand-authored x86-64 instructions implement the runtime. External Python tooling handles placement, relocation, signing and verification. No compiler or assembler participates.

The API profile excludes 301, 302, 303, 307 and 308. Preflight success is restricted to permitted 200 and 204 replies. Navigation and resource loading retain the previous HTTP 200 profile. The 192 KiB buffered body, 32 KiB header and shared 384 KiB document arena bounds still apply. This milestone does not implement arbitrary header exposure, general redirects, cache revalidation, unrestricted text and MIME support or complete Fetch and XHR semantics. These controlled runs do not qualify public sites generally, KVM performance or physical hardware.
