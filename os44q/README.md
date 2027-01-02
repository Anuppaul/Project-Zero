# Zero Browser v17 · R44-Q

[Engineering results](../research/R44-Q.md) · [Signed package](browser.pzapp) · [Checksums](SHA256SUMS) · [Prior version](../os44p/README.md)

[![QEMU guest with the timetable loaded from a private test origin](timetable.png)](timetable.png)

## Using the new profile

The [interpreter](js44q.py), [task queue](jobs44q.py), [idle processing](pump44q.py), [framing](stream44q.py), [response reader](reader44q.py) and [resident mapping](extent44q.py) consist of directly authored x86-64 instruction bytes and data. External Python tools place bytes, resolve branch offsets, sign lab media and verify behavior. The guest executes its own interpreter. There is no compiler or assembler step.

The following example uses a relative URL. With network permission, the browser requests the resource from the same HTTPS origin. The text appears in the existing paragraph.

```html
<body>
  <p id="notice">Waiting</p>
  <script>
    fetch("board")
      .then(response => response.text())
      .then(message => { document.getElementById("notice").textContent = message; })
      .catch(() => { document.getElementById("notice").textContent = "Unavailable"; });
  </script>
</body>
```

The [QEMU test page](live44q.py) includes timers, a fare calculation and a button that updates the timetable. Compare [the initial response](timetable.png) with [the result of the click](boarding.png). The routes, fares and times are test data.

## What runs

- A document can enqueue `queueMicrotask`, `Promise.resolve` or `Promise.reject` with inline `then`, `catch` and `finally` reactions. Settled primitive values and one-argument callbacks are supported. A later reaction goes behind other waiting microtasks.
- `setTimeout` and `setInterval` accept an inline callback and an integer delay in milliseconds. Both return numeric handles. `clearTimeout` and `clearInterval` cancel by handle. The guest reads the resident PIT tick. The host unit test uses an explicit tick input to test boundaries.
- `fetch` accepts a quoted relative or root-relative path. The receiver can read `status` and `ok` or return `response.text()` to the next reaction. JSON is delivered as text. A failed transfer or rejected path enters the rejection chain. The browser can process due timers and repaint while waiting for response bytes.
- The resident owns memory and network authorization. Each new task runs with a browser rollback snapshot. Navigation resets queued work. The profile keeps the R44-P DOM, live collections, CSS and event behavior described in the [previous release](../os44p/README.md#supported-behavior).

## Bounds

| Resource | v17 |
|---|---:|
| Signed package | 121,002 bytes |
| Release RX pages | 31 |
| Live and rollback metadata | 74 pages |
| Managed records | 2,048 |
| Queue slots shared by reactions, timers and requests | 15 |
| Reactions per chain | 4 |
| Callback body | 351 bytes |
| Value or fetch body | 447 bytes |
| Subresource attempts per document, including fetch | 16 |
| Simultaneous HTTPS transfers | 1 |

Use the matching PZXQ0001 package and v17 resident profile. Response handling currently accepts nonempty HTTP 200 bodies with text/plain or application/json MIME types. The text bridge rejects NUL, less-than and ampersand bytes. Requests use the existing origin policy and URL limits. General Promise objects, thenable adoption, lexical closure capture, arbitrary exceptions, async/await, JSON parsing, streaming Fetch bodies, POST and cross-origin requests remain open. The browser implements a subset of the web platform.
## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures.

```sh
(cd os44q && sha256sum -c SHA256SUMS)
python3 -Bu os44q/sign44q.py
python3 -Bu os44q/evidence44q.py
python3 -Bu os44q/packet44q.py
python3 -Bu os44q/script44q.py
python3 -Bu os44q/actions44q.py
python3 -Bu os44q/visits44q.py
python3 -Bu os44q/audit44q.py
python3 -Bu os44q/live44q.py live-run
python3 -Bu os44q/requests44q.py
python3 -Bu os44q/interactive44q.py interactive-run
python3 -Bu os44q/guard44q.py
python3 -Bu os44q/ceiling44q.py
python3 -Bu os44q/integrity44q.py
python3 -Bu os44q/readback44q.py
python3 -Bu os44q/direct44q.py direct-run
python3 -Bu os44q/large44q.py large-run
for mode in book disk images bad
do
  python3 -Bu os44q/regression44q.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44q/check44q.py r12.der r13.der
python3 -Bu os44q/verify44q.py public-run
python3 -Bu os44q/open44q.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44q.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44q.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44q/interop44q.py
python3 -Bu os44q/jobcheck44q.py
python3 -Bu os44q/eventcheck44q.py
python3 -Bu os44q/stylecheck44q.py
python3 -Bu os44q/oracle44q.py --matrix --strict
python3 -Bu os44q/compare44q.py --matrix --strict
```
