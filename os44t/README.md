# Zero Browser v20 · R44-T

[VM evidence](../research/R44-T.md) · [Signed browser](browser.pzapp) · [SHA-256 manifest](SHA256SUMS) · [v19](../os44s/README.md)

[![Zero OS after the private HTTPS service received the upload](upload.png)](upload.png)

The [test page](transfer44t.py) downloads a 131,071-byte text block and submits eight references to that block plus eight final bytes. The server checks the 1 MiB request byte for byte. The screenshot shows the guest displaying the reply. The [profile test](profile44t.py) separately checks [booking](booking.png), [reboot](persisted.png) and [recovery](recovered.png) with synthetic data.

## Upload a body from page data

Grant the browser network access in Zero OS. Serve this page and both endpoints on the same HTTPS host. The source and the response to the POST should each return nonempty HTTP 200 text.

```html
<body>
  <p id="result">Sending</p>
  <script>
    async function save(){
      const source=await fetch("/source");
      const block=await source.text();
      const result=await fetch("/store",{
        method:"POST",body:new Blob([block,block,"Done-now"])
      });
      const message=await result.text();
      document.getElementById("result").textContent=message;
    }
    save();
  </script>
</body>
```

The [request parser](site44t.py) accepts a quoted relative or root-relative URL and ordered options. A body can also be a string or the result of JSON.stringify. For JSON, put `headers:{"Content-Type":"application/json"}` between method and body. Omit body for an empty POST. Forms send named text inputs as application/x-www-form-urlencoded. The [writer](upload44t.py) sends a prefix together with the handshake, then continues headers and body across TLS records. It yields between groups of up to 16 records and retries when the device is busy.

## Persistent state

- Set a host-only cookie with `document.cookie="view=Blue; Path=/; Secure; Max-Age=3600"`. Without a lifetime it belongs to the current window. The [clock and expiry logic](calendar44t.py) accepts integer Max-Age and a fixed GMT date such as `Wed, 21 Jan 2037 07:28:00 GMT`. Max-Age takes precedence, caps positive durations at 400 days and removes the row on a nonpositive duration. Expiry depends on the guest RTC. The working calendar covers 2000–2099.
- Server-set HttpOnly rows remain hidden from scripts and cannot be replaced by them. Path must be / or default to / on a top-level path. Domain and other paths are refused. Strict and Lax tokens are accepted within this same-host profile. It has no general cross-site cookie policy.
- Both [storage areas](storage44t.py) provide length, key(index), getItem, setItem, removeItem and clear. Records share a byte quota per area. Removal compacts the area. A replacement that cannot fit leaves the previous value intact. Replacing a key can change enumeration order.
- The [supervisor](extent44t.py) commits each accepted local change separately. A subsequent script failure cannot undo it. If both new banks are blank, the [importer](legacy44t.py) reads the newest valid v19 localStorage bank. Old banks stay intact. The next persistent mutation writes the new format. Session storage and session cookies end with the window.
- Only use disposable data. One profile shares two plaintext, checksummed banks. An older valid bank may restore earlier values, including cookies. The browser checks their expiry at use. There is no profile encryption, authenticated disk state or profile rollback prevention.

## Resource limits

| Resource | v20 |
|---|---|
| Simultaneous HTTPS | 14 TCP rings under one revocable grant, 15 job slots shared with timers and callbacks |
| [Network memory](dual44t.py) | 96 private RW/NX pages per index through the highest active index, 5.25 MiB at peak |
| POST | Up to 15 immutable string spans, 8 KiB header workspace, 490 payload bytes per continuation record |
| Buffered Fetch body and response headers | 192 KiB and 32 KiB |
| Long strings and response values | 384 KiB shared per document. Reusing spans can send more bytes than the arena holds |
| Web Storage | 57,308 bytes per area including 72 bytes per row plus key and value bytes |
| Cookie jar | 15 rows across hosts, 60-byte name and 300-byte value |
| Origin | Normalized host up to 62 bytes, HTTPS on the service's fixed port |
| Active heap and signed executable mapping | 2,048 records and 312 KiB |

The old eight-connection and 124-byte POST ceilings are gone. Admission remains bounded. A freed lower index is reusable immediately. Memory above the last active index returns to the supervisor. Named async function bodies are limited to 936 bytes. Inline Blob syntax here assembles text spans only. Arbitrary file selection, multipart uploads, streaming from a disk handle, general Blob APIs, cross-origin Fetch, HTTP/2, IndexedDB and full ECMAScript remain outside this profile.

Runtime instructions are hand-written x86-64 bytes. Python places byte sequences, resolves labels, signs packages and runs external tests. The release retains the managed public transport. Direct TLS fixtures use independent disposable signatures.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures. Run the commands sequentially with adequate temporary disk space. Set TMPDIR to a short disk-backed path when the default temporary filesystem is small.

```sh
(cd os44t && sha256sum -c SHA256SUMS)
python3 -Bu os44t/sign44t.py
python3 -Bu os44t/evidence44t.py
python3 -Bu os44t/packet44t.py
python3 -Bu os44t/script44t.py
python3 -Bu os44t/actions44t.py
python3 -Bu os44t/visits44t.py
python3 -Bu os44t/audit44t.py
python3 -Bu os44t/wire44t.py
python3 -Bu os44t/scale44t.py scale-run
python3 -Bu os44t/scale44t.py queue-run --queue
python3 -Bu os44t/transfer44t.py upload-run
python3 -Bu os44t/parallel44t.py
python3 -Bu os44t/migration44t.py
python3 -Bu os44t/profile44t.py profile-run
python3 -Bu os44t/live44t.py live-run
python3 -Bu os44t/requests44t.py
python3 -Bu os44t/pair44t.py pair-run
python3 -Bu os44t/recovery44t.py
python3 -Bu os44t/interactive44t.py interactive-run
python3 -Bu os44t/guard44t.py
python3 -Bu os44t/ceiling44t.py
python3 -Bu os44t/integrity44t.py
python3 -Bu os44t/readback44t.py
python3 -Bu os44t/direct44t.py direct-run
python3 -Bu os44t/large44t.py large-run
for mode in book disk images bad
do
  python3 -Bu os44t/regression44t.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44t/check44t.py r12.der r13.der
python3 -Bu os44t/verify44t.py public-run
python3 -Bu os44t/open44t.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44t.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44t.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44t/sitecheck44t.py
python3 -Bu os44t/interop44t.py
python3 -Bu os44t/jobcheck44t.py
python3 -Bu os44t/valuecheck44t.py
python3 -Bu os44t/eventcheck44t.py
python3 -Bu os44t/stylecheck44t.py
python3 -Bu os44t/oracle44t.py --matrix --strict
python3 -Bu os44t/compare44t.py --matrix --strict
```
