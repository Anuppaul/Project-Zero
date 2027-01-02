# Zero Browser v32 · R44-AE2

**Google Search results remain unverified.** Zero Browser submitted `saturn` from the Google form. The guest displayed a redirect notice. The response contained a JavaScript retry link. Scripts and remote assets were off for that page.

[Google input](google-entry.png) · [Google reply](google-query.png) · [Network and display checks](google.log) · [Research notes](../research/R44-AE2.md)

## An interactive HTTPS test

The [Harbour test site](atlas44ae2.py) supplies a random ticket price in an external script. The page constructs a Fare object and calls an inherited method. It decodes the stop from a query string and reads the hostname from the current document. A click updates a window property, a second click raises an Error, and Reset restores the first fare. Each click goes through the guest input path. The TLS server received one request each for HTML, CSS and JavaScript.

| Add ticket | Attempt a third ticket |
|---|---|
| [![Two tickets](atlas-updated.png)](atlas-updated.png) | [![Limit reached](atlas-error.png)](atlas-error.png) |

[Initial state](atlas-start.png) · [Reset](atlas-reset.png) · [Guest log](atlas.log) · [Independent DOM comparison](atlascheck.log)

## Native execution and limits

The [interpreter](js44ae2.py), [document globals and exceptions](realm44ae2.py), [loop records](modern44ae2.py) and [collector](heap44ae2.py) use direct x86-64 byte records. The layout tools place bytes and resolve references. The signed guest reads the page script at runtime. Python and Chromium run on the test host only.

- Window properties belong to the current document. `self` and `globalThis` resolve to the same object. Selected window-prefixed DOM, storage, timer and fetch calls use the existing guest services. A load callback uses the existing document-ready queue. There is no separate load timing model.
- Location exposes an HTTPS snapshot with href, protocol, hostname, pathname and search. Navigator supplies the browser test identity and platform. URLSearchParams reads bounded query strings with get and has, first-value matching, plus and percent decoding. Mutation and serialization remain open.
- Named constructors bind this. Inherited fields and methods use live parent links, with own-property shadowing. Object.create and Object.getPrototypeOf support the tested object cases. Function expressions and immediate calls use bounded function records. General closures, descriptors and classes remain open.
- Explicit throw, Error messages, nested catch, rethrow and finally use native unwind records. Invalid source, quota exhaustion and resource refusals remain native failures. There is no general engine-generated exception model.
- Additional cases include counted increment and decrement loops, single-return block arrows, checked decimal integer conversion and selected optional access with a default. There is no complete ECMAScript coercion or floating point implementation.
- The profile shares eight function and event records, allows up to three parameters, 60 dense array entries, ten fields per object and a 2,048-step budget. Query strings are limited to 1,024 bytes. The [passive HTML path](portable44ae2.py) still disables scripts and remote assets on many public documents.

Use public test data only. The [signed package](browser.pzapp) is a research build.

## Reproduce

Use the complete repository, an x86-64 Linux host and the existing QEMU, OVMF, swtpm 2.0, Python cryptography and Pillow lab. Keep assertions enabled and run from the repository root. Choose a short disk-backed temporary path and fresh capture directories.

```sh
(cd os44ae2 && sha256sum -c SHA256SUMS)
python3 -Bu os44ae2/sign44ae2.py
python3 -Bu os44ae2/evidence44ae2.py
python3 -Bu os44ae2/coverage44ae2.py
for test in globalscheck compat packet script actions visits wire audit fieldcheck responsecheck listcheck policycheck
do
  python3 -Bu "os44ae2/${test}44ae2.py"
done
for test in atlas tideway journal direct interactive journey pair reuse google follow verify sites
do
  python3 -Bu "os44ae2/${test}44ae2.py" "v32-$test"
done
```

The verifier checks stored receipts. Public VM tests need the [managed lab trust setup](../os44f/trust44f.py). Pages, cookies, certificate dates and search rankings change. The independent transport check uses `python3 -Bu os44ae2/check44ae2.py r12.der r13.der` with [pinned issuer data](../os44g/anchors.json). Private HTTPS trials sign disposable variants with test issuers. The public runs install [browser.pzapp](browser.pzapp).

For offline comparisons use the [reference environment](../os44ac/README.md#external-references). Chromium is a host test reference. Only Zero OS supplies the saved screenshots.

```sh
python3 -Bu os44ae2/realmcheck44ae2.py
python3 -Bu os44ae2/atlascheck44ae2.py os44ae2/atlas.log
python3 -Bu os44ae2/moderncheck44ae2.py
python3 -Bu os44ae2/tidecheck44ae2.py os44ae2/tideway.log
for test in sitecheck formcheck apicheck binarycheck valuecheck jobcheck interop stylecheck eventcheck
do
  python3 -Bu "os44ae2/${test}44ae2.py"
done
python3 -Bu os44ae2/oracle44ae2.py --matrix --strict
python3 -Bu os44ae2/compare44ae2.py --matrix --strict
```

The final command reports known differences with html5lib and exits 1. The [selected syntax probes](coverage.log) cover twelve small programs. No suite establishes general website compatibility.
