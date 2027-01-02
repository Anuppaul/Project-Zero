# Zero Browser v18 · R44-R

[VM results and measurements](../research/R44-R.md) · [Signed package](browser.pzapp) · [Checksums](SHA256SUMS) · [Previous version](../os44q/README.md)

[![Zero OS guest displaying a completed download and a separately fetched fare](finished.png)](finished.png)

In the [concurrent test](pair44r.py) the server deliberately withholds all but the first 1,024 bytes of a download. While it waits, the browser paints a fare from another HTTPS response. Compare the [intermediate frame](partial.png) with the [final frame](finished.png). Both are QEMU captures. The timetable is fictional.

## Running code in a page

The following example expects JSON with an array named `stops`. Each stop has a name and an integer fare. The relative paths resolve under the page's HTTPS origin. The OS grant must be active.

```html
<body>
  <p id="fare">Updating</p>
  <p id="progress">Waiting</p>
  <script>
    let bytes=0;
    fetch("/export").then(r=>r.body.pipeTo(new WritableStream({write(chunk){
      bytes+=chunk.byteLength;
      document.getElementById("progress").textContent="Received "+bytes;
    }})));
    async function update(){
      const service=await fetch("/departures");
      const data=await service.json();
      const saved=JSON.stringify(data.stops[0]);
      const stop=JSON.parse(saved);
      document.getElementById("fare").textContent=stop.name+" / Rs "+stop.fare;
    }
    update();
  </script>
</body>
```

## Implementation

The runtime consists of direct x86-64 instruction bytes. Python places records, resolves offsets, packages the signed image and runs external checks. No compiler, assembler, host JavaScript engine or host JSON parser runs in the guest.

- [Resident network service](dual44r.py) keeps two TCP states, receive rings and disjoint source port ranges under one checked network grant. Each NIC poll checks capacity before dispatching a packet to either connection. Withdrawing the grant clears both states.
- [Browser pump](pump44r.py) saves per-connection TLS and framing data in private NX memory when a read would block. Waiting transfers rotate through the document queue. The UI and JavaScript run cooperatively. Both connections may be outstanding simultaneously.
- [Framing](stream44r.py) consumes HTTP length and chunk boundaries across TLS records. A writable sink receives authenticated payload bytes incrementally. It can inspect the current chunk's byteLength, length and indexed bytes during write. The receive window is reused after each write. The completion reaction runs after final framing and TLS shutdown. A failed write rolls back its page changes and retires the connection.
- [Async functions](await44r.py) retain a cursor, copied function body and local frame in a document task. An awaited fetch resumes with a Response. The text, JSON and Promise.resolve projections resume through microtasks. [Collection](heap44r.py) visits suspended local values.
- [JSON](json44r.py) reads nested data into the existing typed heap. It validates whitespace, delimiters, numbers, UTF-8, escapes and surrogate pairs. A duplicate key updates the earlier value. The serializer walks arrays and objects in storage order. Integer arithmetic uses signed 32-bit values. Larger numbers, fractions and exponents retain their numeric spelling for display and serialization. There is no floating-point arithmetic on these spans.
- [Event recovery](events44r.py) restores the queue, bindings and heap after a failed callback. The long-string allocation cursor is part of the snapshot. [Page mapping](extent44r.py) installs separate RW/NX storage for TLS state and large values and scrubs it on release.

## Supported profile and limits

| Resource | v18 |
|---|---:|
| Signed PZXR0001 package | 124,070 bytes |
| Release executable mapping | 32 pages |
| Additional private storage | 160 pages, 640 KiB |
| Concurrent connections | 2 |
| Shared tasks | 15 |
| Subresource attempts per document | 16 |
| HTTP headers per response | 32 KiB |
| Buffered text or JSON body | 192 KiB per response |
| Document arena for response bytes, JSON strings, keys and serialization | 384 KiB |
| JSON nesting, entries per array, fields per object, key bytes | 12, 60, 10, 15 |
| Managed heap | 2,048 records |
| Reactions per chain and callback body | 4 and 351 bytes |
| Async body and local bindings | 936 bytes and 7 locals |

The 447-byte inline task field no longer limits a Fetch response. The streaming path reuses buffers and was tested with 263,168 bytes. Buffered calls require room for all retained values. Decoding and serialization use additional arena space until navigation. The existing per-edit text builder still limits a single DOM text edit to 1,023 bytes.

Use quoted relative or root-relative GET paths and nonempty HTTP 200 text/plain or application/json responses. Buffered projection excludes NUL, less-than and ampersand. The JSON string decoder also refuses these after unescaping. The sink supports the inline pipeTo and write form above. General ReadableStream readers, arbitrary sink objects, POST and cross-origin requests remain open.

The async profile accepts named zero-argument functions invoked as statements and local declarations awaiting fetch, response.text(), response.json() or Promise.resolve(). General async return promises, arbitrary await expressions, closures, try/catch and complete ECMAScript or Fetch conformance remain open. The inherited DOM and event profile is described in [R44-Q](../os44q/README.md).

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures.

```sh
(cd os44r && sha256sum -c SHA256SUMS)
python3 -Bu os44r/sign44r.py
python3 -Bu os44r/evidence44r.py
python3 -Bu os44r/packet44r.py
python3 -Bu os44r/script44r.py
python3 -Bu os44r/actions44r.py
python3 -Bu os44r/visits44r.py
python3 -Bu os44r/audit44r.py
python3 -Bu os44r/live44r.py live-run
python3 -Bu os44r/requests44r.py
python3 -Bu os44r/pair44r.py pair-run
python3 -Bu os44r/recovery44r.py
python3 -Bu os44r/interactive44r.py interactive-run
python3 -Bu os44r/guard44r.py
python3 -Bu os44r/ceiling44r.py
python3 -Bu os44r/integrity44r.py
python3 -Bu os44r/readback44r.py
python3 -Bu os44r/direct44r.py direct-run
python3 -Bu os44r/large44r.py large-run
for mode in book disk images bad
do
  python3 -Bu os44r/regression44r.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44r/check44r.py r12.der r13.der
python3 -Bu os44r/verify44r.py public-run
python3 -Bu os44r/open44r.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44r.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44r.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44r/interop44r.py
python3 -Bu os44r/jobcheck44r.py
python3 -Bu os44r/valuecheck44r.py
python3 -Bu os44r/eventcheck44r.py
python3 -Bu os44r/stylecheck44r.py
python3 -Bu os44r/oracle44r.py --matrix --strict
python3 -Bu os44r/compare44r.py --matrix --strict
```
