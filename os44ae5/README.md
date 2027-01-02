# Zero Browser v35 · Dynamic classic scripts

[Research and limitations](../research/R44-AE5.md) · [Signed package](browser.pzapp) · [Evidence verifier](evidence44ae5.py) · [Manifest](SHA256SUMS)

**Google results remain unverified.** Both live submissions of `saturn` displayed the Google redirect notice in passive mode. [Form](google-entry.png) · [Response](google-query.png) · [Repeat response](repeat-query.png)

## What runs in the guest

The [CityPass test](metro44ae5.py) creates three script elements. The nonce check blocks one before transfer. The next sets a fee from inline text. A third requests a same-origin price script, runs its callback and updates the page. Two guest clicks change the quantity without another request.

[One pass](metro-start.png) · [Two passes](metro-added.png) · [Reset](metro-reset.png) · [TLS and VM log](metro.log) · [Independent comparison](metrocheck.log)

[Handwritten runtime records](dynamic44ae5.py) use the existing interpreter, HTTPS transport and document-owned storage. The loader copies script strings to private data pages. Guest execution uses no compiler, assembler, JIT, Python or external JavaScript engine. Python performs byte layout, packaging and verification on the host.

| Feature | Tested scope |
|---|---|
| JS syntax | Dollar signs in identifiers, comma-separated simple declarations, whitespace comments, balanced blocks, two function invocation forms and zero-argument arrow IIFEs |
| Runtime | Simple logical defaults, identifier guards with short-circuit behavior and a parent scope for an immediately invoked zero-argument function using `.call(this)` |
| Nested execution | Standalone `eval` statements for supported string inputs without an enforcing CSP. The interpreter shares the statement and depth limits |
| Dynamic script elements | Exact `document.createElement("script")` or single-quoted spelling, direct variable handles, `nonce`, `text`, `textContent`, `src` and external `onload` |
| Scheduling | Inline execution on insertion. Serial same-origin external loads during document preparation and after DOMContentLoaded, before window load |
| Limits | Eight script handles per document, eight function or listener records, eight levels of statement nesting and the existing 2,048-statement budget |

The dynamic path accepts `document.head` or `document.body` with `append` or `appendChild`. It has no general script-node reflection, dynamic module imports, arbitrary post-load insertion, full event loop, error events or complete ECMAScript semantics. URL handling requires a root-relative source. The [v34 script policy and module limits](../os44ae4/README.md#supported-scope) still apply. An enforced policy plus a literal inline `eval(` marker selects passive mode. The check is conservative and can match text in comments and strings. This experimental build is unsuitable for sensitive browsing.

## Interpreting the Google diagnostic

The public run uses the signed package. After guest teardown, [prefix44ae5.py](prefix44ae5.py) separately submits complete leading script elements and the response's enforcing CSP field to the native host test harness. Network transfers are disabled. The diagnostic omits the rest of the document. It neither inserts results into the VM nor supplies a replacement UI. The public session and the isolated tests measure different things.

## Reproduce

Use the complete repository, an x86-64 Linux host and the existing QEMU, OVMF, swtpm 2.0, Python cryptography and Pillow lab. Keep assertions enabled and run from the repository root. Choose a short disk-backed temporary path and fresh capture directories.

```sh
(cd os44ae5 && sha256sum -c SHA256SUMS)
python3 -Bu os44ae5/sign44ae5.py
python3 -Bu os44ae5/evidence44ae5.py
python3 -Bu os44ae5/coverage44ae5.py
python3 -Bu os44ae5/measure44ae5.py
for test in dynamiccheck scriptpolicy schedulecheck globalscheck compat packet script actions visits wire audit fieldcheck responsecheck listcheck policycheck
do
  python3 -Bu "os44ae5/${test}44ae5.py"
done
for test in metro signal quay wharf pier atlas tideway journal direct interactive journey pair reuse google follow verify sites
do
  python3 -Bu "os44ae5/${test}44ae5.py" "v35-$test"
done
python3 -Bu os44ae5/google44ae5.py v35-repeat
```

The verifier checks stored receipts. Public VM tests need the [managed lab trust setup](../os44f/trust44f.py). Pages, cookies, certificate dates and search rankings change. The independent transport check uses `python3 -Bu os44ae5/check44ae5.py r12.der r13.der` with [pinned issuer data](../os44g/anchors.json). Private HTTPS trials sign disposable variants with test issuers. The public runs install [browser.pzapp](browser.pzapp).

For offline comparisons use the [reference environment](../os44ac/README.md#external-references). Chromium is a host test reference. Only Zero OS supplies the saved screenshots.

```sh
python3 -Bu os44ae5/dynamiccompare44ae5.py
python3 -Bu os44ae5/metrocheck44ae5.py os44ae5/metro.log
python3 -Bu os44ae5/policycompare44ae5.py
python3 -Bu os44ae5/quaycheck44ae5.py os44ae5/quay.log
python3 -Bu os44ae5/ordercheck44ae5.py
python3 -Bu os44ae5/piercheck44ae5.py os44ae5/pier.log
python3 -Bu os44ae5/realmcheck44ae5.py
python3 -Bu os44ae5/atlascheck44ae5.py os44ae5/atlas.log
python3 -Bu os44ae5/moderncheck44ae5.py
python3 -Bu os44ae5/tidecheck44ae5.py os44ae5/tideway.log
for test in sitecheck formcheck apicheck binarycheck valuecheck jobcheck interop stylecheck eventcheck
do
  python3 -Bu "os44ae5/${test}44ae5.py"
done
python3 -Bu os44ae5/oracle44ae5.py --matrix --strict
python3 -Bu os44ae5/compare44ae5.py --matrix --strict
```

The final command reports known differences with html5lib and exits 1. The [selected syntax probes](coverage.log) cover twelve small programs. No suite establishes general website compatibility.
