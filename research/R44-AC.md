# R44-AC · Zero Browser v29 on Zero OS

2 January 2027 · [Parent f94b287](https://github.com/Anuppaul/Project-Zero/commit/f94b287d2ddfe48edd52bcb6778c81cd4014ba11) · [Reproduction guide](../os44ac/README.md) · [Signed package](../os44ac/browser.pzapp)

## What a user can open

**Google did not display.** We installed the distributed package, granted networking and typed both addresses into Zero Browser with QMP. The [probe](../os44ac/google44ac.py) reads the address, UI, guest counters and draw commands. It also captures the display after each attempt. The [record](../os44ac/google.log) includes successful teardown checks. Those checks do not count toward website compatibility.

| Address | Guest observation | Result |
|---|---|---|
| www.google.com | 94,021 wire bytes, 92,383 decoded bytes, phase 23, UI 7 | [Previous local page with error](../os44ac/www-google-com.png) |
| google.com | UI 7, previous local URL, identical display hash | [Same screen](../os44ac/google-com.png) |

Phase 23 covers document processing after the transfer. It does not isolate the first unsupported construct. The second attempt retained the earlier wire counter, so that number cannot establish a second full download. Neither case displayed a search box or produced a Google result. There was no alternate desktop browser, generated page or reader substitution in this trial.

The project's machine-code authoring workflow and the guest's web capabilities are separate. No built-in AI model, autonomous browser agent or AI-operated end-to-end website workflow was qualified here. The browser has a bounded JavaScript interpreter, CSS and DOM features. The results below are individual trials. There is no representative coverage percentage for the web.

### Public sites that displayed

The same [distributed build](../os44ac/verify.log) opened [CERN](../os44ac/cern.png), followed the [World Wide Web project link](../os44ac/project.png) and restored scroll row 13 across history navigation. It displayed an [HTTPBin article](../os44ac/novel.png). The native search workflow processed 342,143 bytes for the Brave query `saturn`, presented [eight results](../os44ac/search.png) in its own layout and opened the [confirmation screen](../os44ac/confirm.png) for the Wikipedia link. This did not test Wikipedia itself. These live samples used the lab's managed proxy.

## Revalidation after reboot

[![Guest after a 304 response](../os44ac/revalidated.png)](../os44ac/journey.log)

The [controlled origin](../os44ac/journey44ac.py) uses a disposable issuer and a separately signed guest package. On both boots it observes exactly `/start`, `/route/home`, `/route/map`, `/station` in that order. A bodyless 302 selects the root path, then a 308 with an intermediate body selects the sibling. The address bar reports the final page. The initial API request carries no validator. The next boot sends `If-None-Match: "Map-9"`. The server replies with 304 and no body. The page reads **Howrah** and **200 OK**. [Arrival](../os44ac/arrival.png) and [revalidation](../os44ac/revalidated.png) have the same RGB digest.

The external oracle constructs the two expected 98,304-byte bank images independently. After the initial response they contain generation 1 and a blank bank. During revalidation the browser retires the old entry at generation 2 and writes the merged representation at generation 3. The guest disk matched each expected image. A failure between these commits may leave a cache miss.

| Native operation | Location and boundary |
|---|---|
| Page navigation | [Redirect path](../os44ac/navigation44ac.py) uses the existing header scanner, eight-hop ceiling, original authority and a separate navigation record. Only ordinary HTTPS GETs qualify. The browser resets pending history selection after a failed load. |
| Persistent entry | [Serializer](../os44ac/durable44ac.py) uses 448 bytes between the last saved cookie and bank digest. The leading 124 bytes store format, host, path and length metadata. At most 324 bytes remain for status text, fields and body together. The directory and string pointers are rebuilt in document memory. |
| Isolation | A saved entry requires a matching origin and path, an eligible buffered Fetch with ETag and an empty cookie jar. Network revalidation is mandatory after restoring. The profile is plaintext with a corruption checksum. It offers no protection against deliberate disk changes or rollback. Use disposable data. |
| Streaming | [Stream state](../os44ac/stream44ac.py) and [lane layout](../os44ac/layout44ac.py) keep 32 KiB of headers separate from the 208 KiB buffered body, upload continuation and redirect state. The writable sink can drain larger transfers. The [callback](../os44ac/jobs44ac.py) supports in-range `at()` with negative indexing. |

The [native cache probes](../os44ac/cachecheck.log) exercised the exact serialized capacity and one byte beyond, each of eleven malformed length slots, a changed host, a changed query and mutation eviction. The [framing probe](../os44ac/checked.log) checked all 400 status numbers with an untyped zero-length response, five redirect codes with nonempty bodies, twenty complete transfers, twenty truncations and 192 buffer-boundary trials. An empty 200 can complete framing but cannot supply a page.

## Streaming and comparison results

The [streaming test](../os44ac/pair.log) paused the sender after 1,024 body bytes. A separate JSON reply supplied the fare and station before the stream resumed. The [intermediate frame](../os44ac/partial.png) and [final frame](../os44ac/finished.png) show the change. The sink counted 1,049,600 bytes over 129 writes and verified the sum of their final bytes. This checks length and sampled content. It does not hash the entire stream.

The [queue test](../os44ac/surge.log) held sixteen HTTPS replies with 1,536 network pages allocated. After one completed the next request entered while fifteen were still held. The page count returned to zero. The [interactive test](../os44ac/interactive.log) covered keyboard input, form submission and branching history. An earlier intermittent history failure has no confirmed root cause.

| Independent comparison | Observed |
|---|---|
| [Chromium DOM](../os44ac/chromium.log) | 52/52 fragments and 324/324 crossed-tag cases |
| [html5lib DOM](../os44ac/matrix.log) | 51/52 fragments and 303/324 crossed-tag cases. The strict comparison reported differences. |
| [Script, DOM and arrays](../os44ac/interop.log) | 224 matching examples |
| [Response status](../os44ac/outcomecheck.log) | 13 matching values. Chromium and Zero Browser differed on malformed status 6x1. |

These are selected test inputs. The references run externally and are absent from the guest.

## Package and scope

The signed package weighs 143,005 bytes. Its SHA-256 is `00c29c1d732ea04a5a96a7c5d35adddb0192a14e7bbcca1c5146b8840432d3e9`. The [decoder comparison](../os44ac/packet.log) reports 152,189 executable bytes including 26 alignment bytes. Runtime instructions are literal x86-64 bytes. Python handles external placement, signing, lab orchestration and verification. No compiler or assembler generates guest code.

VM trials use QEMU TCG, OVMF and swtpm 2.0 via TPM TIS. They do not qualify KVM, a physical PC, long-duration stability or production security. The managed public transport differs from the direct TLS 1.3 test fixtures. The browser still lacks general cross-host redirect handling, full ECMAScript and web-platform conformance. Google compatibility remains open.

## Verification record

Several initial VM processes were killed during simultaneous lab runs. Other runs hit QMP timeouts or failed while loading dependent assets. We limited parallelism and repeated the affected scenarios. The first reuse fixture expected no disk changes. We corrected its external oracle to construct both 96 KiB banks from the expected HTTP fields and generations before comparing the whole disk. The [reboot fixture](../os44ac/journey44ac.py) independently checks persisted data before and after restart. The signed guest package stayed unchanged across these retries.

The [evidence verifier](../os44ac/evidence44ac.py) checks five runs of the distributed build, 37 separately signed controlled-origin builds and two media error cases. The two Google failures come from an additional session. The verifier checks that they were recorded as failures. The [manifest](../os44ac/SHA256SUMS) covers the package, byte records, external tests, receipts and captures.
