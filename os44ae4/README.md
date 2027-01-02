# Zero Browser v34 · Script policy and JavaScript modules

[Research](../research/R44-AE4.md) · [Package](browser.pzapp) · [Evidence verifier](evidence44ae4.py) · [Manifest](SHA256SUMS)

The guest checks the document's HTTP script policy before it schedules a script or requests its source. On the [private HTTPS test page](quay44ae4.py), a nonce permits the initialization script and an inline module. Two other scripts attempt to change the passenger count without a matching nonce. The browser skips both. Two modules import the same fare from a third module. Changing the ticket count exercises a listener in the original module environment.

[One passenger](quay-start.png) · [Two passengers](quay-added.png) · [Reset](quay-reset.png) · [Guest log](quay.log) · [Chromium comparison](quaycheck.log)

The [second test](wharf.log) records actual requests on two pages. The first allows one external script by nonce. The next page denies scripts, including one carrying the previous nonce.

## Supported scope

* [Script policy](csp44ae4.py) selects the first directive at the highest supported precedence, from `script-src-elem`, `script-src` and `default-src`. One enforcing HTTP field is supported. Multiple enforcing fields and comma-separated policies disable script execution. Report-only fields confer no permission. The parser compares at most four case-sensitive base64 nonce values of up to 126 bytes each. It recognizes restricted forms of `'self'` and `'unsafe-inline'`. It requires an explicit matching nonce under `'strict-dynamic'` and does not propagate trust.
* [Module loading](modules44ae4.py) accepts quoted `type="module"` and at most eight records per document. It supports a single leading static import of a literal root-relative path, either for side effects or one named value, and one `export const`. The loader compares paths byte for byte and evaluates a dependency first. Each module has 20 local binding slots. The interpreter copies the imported cell. Cycles, missing exports, async modules, cross-origin imports and unsupported paths fail. No dynamic imports, import maps, live binding semantics or top-level await.
* [Browser properties](realm44ae4.py) expose string snapshots of `document.URL`, `document.documentURI`, `document.domain`, `document.contentType`, `location.origin`, `window.origin` and `navigator.language` for the HTTPS HTML profile. The language is fixed at en-US. Origins assume the standard HTTPS port.
* [Compatibility handling](portable44ae4.py) can leave scripts and remote assets off. The new check looks for the literal `eval(` in inline script text before executing any script. This conservative scan can match a string or comment. It cannot recognize every unsupported program. A nonce alone never enables dynamic code generation.

This is an experimental interpreter with a subset of CSP for script elements. It lacks general meta policies, hash authorization, policy reporting, full source expressions and enforcement across all resource types. Do not rely on this build for sensitive browsing. Google Search results and click-through remain open. See the [form submission](google-entry.png), [reply](google-query.png) and [public session](google.log).

All guest changes use explicit x86-64 byte records. Python supplies byte layout, packaging, fixtures and verification outside the guest. The VM does not call an external JavaScript engine.

## Reproduce

Use the complete repository, an x86-64 Linux host and the existing QEMU, OVMF, swtpm 2.0, Python cryptography and Pillow lab. Keep assertions enabled and run from the repository root. Choose a short disk-backed temporary path and fresh capture directories.

```sh
(cd os44ae4 && sha256sum -c SHA256SUMS)
python3 -Bu os44ae4/sign44ae4.py
python3 -Bu os44ae4/evidence44ae4.py
python3 -Bu os44ae4/coverage44ae4.py
python3 -Bu os44ae4/measure44ae4.py
for test in scriptpolicy schedulecheck globalscheck compat packet script actions visits wire audit fieldcheck responsecheck listcheck policycheck
do
  python3 -Bu "os44ae4/${test}44ae4.py"
done
for test in quay wharf pier atlas tideway journal direct interactive journey pair reuse google follow verify sites
do
  python3 -Bu "os44ae4/${test}44ae4.py" "v34-$test"
done
```

The verifier checks stored receipts. Public VM tests need the [managed lab trust setup](../os44f/trust44f.py). Pages, cookies, certificate dates and search rankings change. The independent transport check uses `python3 -Bu os44ae4/check44ae4.py r12.der r13.der` with [pinned issuer data](../os44g/anchors.json). Private HTTPS trials sign disposable variants with test issuers. The public runs install [browser.pzapp](browser.pzapp).

For offline comparisons use the [reference environment](../os44ac/README.md#external-references). Chromium is a host test reference. Only Zero OS supplies the saved screenshots.

```sh
python3 -Bu os44ae4/policycompare44ae4.py
python3 -Bu os44ae4/quaycheck44ae4.py os44ae4/quay.log
python3 -Bu os44ae4/ordercheck44ae4.py
python3 -Bu os44ae4/piercheck44ae4.py os44ae4/pier.log
python3 -Bu os44ae4/realmcheck44ae4.py
python3 -Bu os44ae4/atlascheck44ae4.py os44ae4/atlas.log
python3 -Bu os44ae4/moderncheck44ae4.py
python3 -Bu os44ae4/tidecheck44ae4.py os44ae4/tideway.log
for test in sitecheck formcheck apicheck binarycheck valuecheck jobcheck interop stylecheck eventcheck
do
  python3 -Bu "os44ae4/${test}44ae4.py"
done
python3 -Bu os44ae4/oracle44ae4.py --matrix --strict
python3 -Bu os44ae4/compare44ae4.py --matrix --strict
```

The final command reports known differences with html5lib and exits 1. The [selected syntax probes](coverage.log) cover twelve small programs. No suite establishes general website compatibility.
