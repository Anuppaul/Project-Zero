# Zero Browser v33 · R44-AE3

**Google results remain open.** The browser submitted `saturn` through Google's search form. Google returned a redirect notice. The guest selected passive HTML for both pages after finding nonce-bearing script tags. The response contained an enable-JavaScript retry link.

[Google input](google-entry.png) · [Google reply](google-query.png) · [Public run](google.log) · [Research notes](../research/R44-AE3.md)

## A page with active scripts

The [Riverline fixture](pier44ae3.py) serves HTML, CSS and three JavaScript files over private HTTPS. Its timetable only appears when the script and lifecycle sequence completes in the expected order and the async signal has arrived. The first deferred script receives a random capacity. The second installs two click handlers. No server request is needed after loading.

| Before reservation | After reservation |
|---|---|
| [![Boarding open](pier-boarding.png)](pier-boarding.png) | [![Seat reserved](pier-reserved.png)](pier-reserved.png) |

[Released seat](pier-released.png) · [Guest log](pier.log) · [Independent browser comparison](piercheck.log)

## Native execution and limits

- The [loader hooks](application44ae3.py) enter the [native scheduler](lifecycle44ae3.py) in the signed RX extension. Each new document gets fresh counters and a private queue. Classic inline scripts execute at the parser, including inline scripts with defer or async. Data blocks such as application/json remain inert.
- The guest copies deferred external bodies out of the reusable transport buffer into document-owned non-executable storage. They run in discovery order after parsing. Async takes precedence over defer and runs on delivery. The existing document loader still retrieves resources serially. The async case does not provide parallel downloads or arbitrary network completion order.
- The [interpreter](js44ae3.py) exposes document.readyState, readystatechange, DOMContentLoaded and window load. The guest dispatches the interactive transition before deferred scripts, then DOMContentLoaded, then the complete transition and load. The existing microtask queue drains after scripts and callbacks. Property assignment, replacement and null cancellation cover the tested onload and onreadystatechange cases.
- The loader supports a limited set of quoted attributes and classic script MIME types. There are 32 total subresource requests, 16 deferred slots, eight shared listener/function records, a bounded string arena and a 2,048-step execution budget. The [previous language restrictions](../os44ae2/README.md#native-execution-and-limits) still apply. This version separates the previously shared load and DOMContentLoaded timing.
- The [compatibility path](portable44ae3.py) continues to disable scripts and remote assets for selected unsupported documents. A script path containing a recognized jQuery filename pattern selects this path before the first request. This is a conservative compatibility heuristic that can classify unrelated scripts with similar names. CSP nonce enforcement, full module loading, dynamic script insertion, full ECMAScript support and a general browser event loop remain open.

The guest executes direct x86-64 records. Python handles layout, packaging, test sites and verification outside Zero OS. Chromium runs only as an external comparison. Use public test data only.

## Reproduce

Use the complete repository, an x86-64 Linux host and the existing QEMU, OVMF, swtpm 2.0, Python cryptography and Pillow lab. Keep assertions enabled and run from the repository root. Choose a short disk-backed temporary path and fresh capture directories.

```sh
(cd os44ae3 && sha256sum -c SHA256SUMS)
python3 -Bu os44ae3/sign44ae3.py
python3 -Bu os44ae3/evidence44ae3.py
python3 -Bu os44ae3/coverage44ae3.py
for test in schedulecheck globalscheck compat packet script actions visits wire audit fieldcheck responsecheck listcheck policycheck
do
  python3 -Bu "os44ae3/${test}44ae3.py"
done
for test in pier atlas tideway journal direct interactive journey pair reuse google follow verify sites
do
  python3 -Bu "os44ae3/${test}44ae3.py" "v33-$test"
done
```

The verifier checks stored receipts. Public VM tests need the [managed lab trust setup](../os44f/trust44f.py). Pages, cookies, certificate dates and search rankings change. The independent transport check uses `python3 -Bu os44ae3/check44ae3.py r12.der r13.der` with [pinned issuer data](../os44g/anchors.json). Private HTTPS trials sign disposable variants with test issuers. The public runs install [browser.pzapp](browser.pzapp).

For offline comparisons use the [reference environment](../os44ac/README.md#external-references). Chromium is a host test reference. Only Zero OS supplies the saved screenshots.

```sh
python3 -Bu os44ae3/ordercheck44ae3.py
python3 -Bu os44ae3/piercheck44ae3.py os44ae3/pier.log
python3 -Bu os44ae3/realmcheck44ae3.py
python3 -Bu os44ae3/atlascheck44ae3.py os44ae3/atlas.log
python3 -Bu os44ae3/moderncheck44ae3.py
python3 -Bu os44ae3/tidecheck44ae3.py os44ae3/tideway.log
for test in sitecheck formcheck apicheck binarycheck valuecheck jobcheck interop stylecheck eventcheck
do
  python3 -Bu "os44ae3/${test}44ae3.py"
done
python3 -Bu os44ae3/oracle44ae3.py --matrix --strict
python3 -Bu os44ae3/compare44ae3.py --matrix --strict
```

The final command reports known differences with html5lib and exits 1. The [selected syntax probes](coverage.log) cover twelve small programs. No suite establishes general website compatibility.
