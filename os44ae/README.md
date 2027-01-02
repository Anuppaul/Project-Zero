# Zero Browser v31 · R44-AE

**Google results remain open.** The signed browser displayed Google's form and submitted `saturn`. The returned page requested JavaScript. The browser still selects the labelled HTML mode for this document, which disables its scripts and remote assets. A separate Brave search reached the IANA site.

[Google form](google-entry.png) · [Actual Google reply](google-query.png) · [Brave results](follow-results.png) · [IANA](follow-opened.png) · [Research notes](../research/R44-AE.md)

## A page that runs JavaScript in Zero OS

The [private Tideway site](tideway44ae.py) serves HTML, a stylesheet and a separate script over TLS. It supplies a random capacity on each run. Click **Available only** to filter out sold-out departures. Click **All departures** to restore them. The test sends real mouse input to QEMU. It checks the displayed values and ensures only three requests reached the server.

| Initial page | After filtering |
|---|---|
| [![All departures](tideway-departures.png)](tideway-departures.png) | [![Available only](tideway-available.png)](tideway-available.png) |

[Restored page](tideway-restored.png) · [Guest log](tideway.log) · [Independent DOM comparison](tidecheck.log)

## Engine changes

The [x86-64 records](modern44ae.py) extend the [existing interpreter](js44ae.py). The guest parses the page's JavaScript. The external test harness does not convert it to instructions or perform the page's calculations.

- Dense arrays support expression arrow callbacks on `map`, `filter`, `some`, `every`, `findIndex` and `reduce`. A reduction requires two parameters and an initial value. Other callbacks accept a value and an optional index. A callback can read enclosing local variables.
- `for (const row of rows)` and `for (let row of rows)` iterate arrays in braced blocks. Each loop restores its prior binding. Function returns can exit the loop.
- Interpolated strings support scalar substitutions and bounded escapes. Text goes through the existing document edit path. The interpreter refuses unsafe text, excessive lengths and invalid values.
- Boolean conditions consume typed values. The engine checks string contents for strict equality. It accepts a use-strict directive and statement-level block comments. Full strict mode semantics remain open.

Limits include 60 dense array entries, eight call frames, 2,048 statement and iteration steps per budget, and 1,024 bytes per template across up to eight simultaneous staging spans. The expression evaluator uses checked integers. This subset omits general closures, block-bodied array callbacks, complete coercion, classes and many browser APIs. It can reject valid pages or display a simplified version. Use public test data only.

## Reproduce

Use the complete repository, an x86-64 Linux host and the existing QEMU, OVMF, swtpm 2.0, Python cryptography and Pillow lab. Keep assertions enabled and run from the repository root. Choose a short disk-backed temporary path and fresh capture directories.

```sh
(cd os44ae && sha256sum -c SHA256SUMS)
python3 -Bu os44ae/sign44ae.py
python3 -Bu os44ae/evidence44ae.py
python3 -Bu os44ae/coverage44ae.py
for test in compat packet script actions visits wire audit fieldcheck responsecheck listcheck policycheck
do
  python3 -Bu "os44ae/${test}44ae.py"
done
for test in tideway journal direct interactive journey pair reuse google follow verify sites
do
  python3 -Bu "os44ae/${test}44ae.py" "v31-$test"
done
```

The verifier checks stored receipts. Public VM tests need the [managed lab trust setup](../os44f/trust44f.py). Pages, cookies, certificate dates and search rankings change. The independent transport check uses `python3 -Bu os44ae/check44ae.py r12.der r13.der` with [pinned issuer data](../os44g/anchors.json). Private HTTPS trials sign disposable variants with test issuers. The public runs install [browser.pzapp](browser.pzapp).

For offline comparisons use the [reference environment](../os44ac/README.md#external-references). Chromium is a host test reference. Only Zero OS supplies the saved screenshots.

```sh
python3 -Bu os44ae/moderncheck44ae.py
python3 -Bu os44ae/tidecheck44ae.py os44ae/tideway.log
for test in sitecheck formcheck apicheck binarycheck valuecheck jobcheck interop stylecheck eventcheck
do
  python3 -Bu "os44ae/${test}44ae.py"
done
python3 -Bu os44ae/oracle44ae.py --matrix --strict
python3 -Bu os44ae/compare44ae.py --matrix --strict
```

The final command reports known differences with html5lib and exits 1. The [selected syntax probes](coverage.log) include intentionally unsupported examples. No suite establishes general website compatibility.
