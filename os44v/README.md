# Zero Browser v22 · R44-V

[VM evidence](../research/R44-V.md) · [Signed browser](browser.pzapp) · [SHA-256 manifest](SHA256SUMS) · [v21](../os44u/README.md)

[![Two files and the HTTPS destination in the Zero OS address bar](selected.png)](selected.png)

## Send files while the page stays open

1. Grant network access and open a receiving HTTPS page. It must accept multipart POST at the current path, with one field named `file` per selection. Use disposable data.
2. Press **O** in the browser, **V** in Files, then select a dense file and press **A**. Repeat **O**, **V**, selection and **A** to add a file. The volume's **O** action still opens HTML.
3. Read the filenames and destination in the address bar. Press **Y** once to send the group or **Esc** to discard it. During transfer, **Esc** stops further delivery. The server may already have received bytes.
4. Keep this document open. The guest can process clicks and independent requests while the upload runs. The address bar reports completion for a supported HTTP 200 text or JSON reply. The response does not replace the page.

[![The page received a separate service response while the upload reply was held](working.png)](working.png)

The [resident picker](access44v.py) holds four selection slots. The combined confirmation, including the destination, must fit in 45 bytes. Long names reduce the usable count. Each name uses up to 19 ASCII letters, digits, periods, underscores or hyphens. The [browser](attach44v.py) accepts nonempty files up to 1 GiB each, subject to volume capacity and a 32-bit aggregate length including framing. The [VM run](multi.log) covers two files of 65,539 and 12,345 bytes. The per-request timestamp separator has no payload collision scan. This command is specific to Files. General HTML file inputs, persistent background tasks and resumable transfer remain open.

See [completion](sent.png), [cancellation](cancel.log), [single file](diskpost.log), [1 MiB page upload](upload.png) and [recovered profile](recovered.png).

## Reassign script variables

The [script runtime](js44v.py) supports replacing mutable strings, booleans and null values in its declaration subset. Reassigning a variable after queueing a request leaves earlier POST snapshots intact. See [the script comparisons](sitecheck.log) and [the simultaneous POST test](parallel.log).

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

The [request parser](site44v.py) accepts a quoted relative or root-relative URL and ordered options. A body can also be a string or the result of JSON.stringify. For JSON, put `headers:{"Content-Type":"application/json"}` between method and body. Omit body for an empty POST. Forms send named text inputs as application/x-www-form-urlencoded. The [writer](upload44v.py) sends a prefix together with the handshake, then continues headers and body across TLS records. It yields between groups of up to 16 records and retries when the device is busy.

## Persistent state

- Set a host-only cookie with `document.cookie="view=Blue; Path=/; Secure; Max-Age=3600"`. Without a lifetime it belongs to the current window. The [clock and expiry logic](calendar44v.py) accepts integer Max-Age and a fixed GMT date such as `Wed, 21 Jan 2037 07:28:00 GMT`. Max-Age takes precedence, caps positive durations at 400 days and removes the row on a nonpositive duration. Expiry depends on the guest RTC. The working calendar covers 2000–2099.
- Server-set HttpOnly rows remain hidden from scripts and cannot be replaced by them. Path must be / or default to / on a top-level path. Domain and other paths are refused. Strict and Lax tokens are accepted within this same-host profile. It has no general cross-site cookie policy.
- Both [storage areas](storage44v.py) provide length, key(index), getItem, setItem, removeItem and clear. Records share a byte quota per area. Removal compacts the area. A replacement that cannot fit leaves the previous value intact. Replacing a key can change enumeration order.
- The [supervisor](extent44v.py) alternates between two 96 KiB banks and commits each accepted local change separately. A subsequent script failure cannot undo it. If both new banks are blank, the [importer](legacy44v.py) reads the newest valid v20 profile, including persistent cookies. If that area is also blank it checks v19 localStorage. Old banks stay intact. The next persistent mutation writes the new format. Session storage and session cookies end with the window.
- Only use disposable data. One profile shares two plaintext, checksummed banks. An older valid bank may restore earlier values, including cookies. The browser checks their expiry at use. There is no profile encryption, authenticated disk state or profile rollback prevention.

## Resource limits

| Resource | v22 |
|---|---|
| Simultaneous HTTPS | 16 TCP rings under one revocable grant, 17 job slots shared with timers and callbacks |
| [Network memory](dual44v.py) | 96 private RW/NX pages per index through the highest active index, 6 MiB at peak |
| POST | Up to 15 immutable string spans, 8 KiB header workspace, 490 payload bytes per continuation record |
| Buffered Fetch body and response headers | 192 KiB and 32 KiB |
| Long strings and response values | 384 KiB shared per document. Reusing spans can send more bytes than the arena holds |
| Web Storage | 90,076 bytes per area including 72 bytes per row plus key and value bytes |
| Cookie jar | 15 rows across hosts, 60-byte name and 300-byte value |
| Origin | Normalized host up to 62 bytes, HTTPS on the service's fixed port |
| Active heap and signed executable mapping | 2,048 records and 312 KiB |

Admission remains bounded. A freed lower index is reusable immediately. Memory above the last active index returns to the supervisor. Named async function bodies are limited to 936 bytes. Inline Blob syntax here assembles text spans only. General Blob APIs, cross-origin Fetch, HTTP/2, IndexedDB and full ECMAScript remain outside this profile.

Runtime instructions are hand-written x86-64 bytes. Python places byte sequences, resolves labels, signs packages and runs external tests. The release retains the managed public transport. Direct TLS fixtures use independent disposable signatures.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures. Run the commands sequentially with adequate temporary disk space. Set TMPDIR to a short disk-backed path when the default temporary filesystem is small.

```sh
(cd os44v && sha256sum -c SHA256SUMS)
python3 -Bu os44v/sign44v.py
python3 -Bu os44v/evidence44v.py
python3 -Bu os44v/packet44v.py
python3 -Bu os44v/script44v.py
python3 -Bu os44v/actions44v.py
python3 -Bu os44v/visits44v.py
python3 -Bu os44v/audit44v.py
python3 -Bu os44v/wire44v.py
python3 -Bu os44v/scale44v.py scale-run
python3 -Bu os44v/scale44v.py queue-run --queue
python3 -Bu os44v/multi44v.py multi-run
python3 -Bu os44v/cancel44v.py cancel-run
python3 -Bu os44v/diskpost44v.py disk-upload-run
python3 -Bu os44v/upgrade44v.py
python3 -Bu os44v/transfer44v.py upload-run
python3 -Bu os44v/parallel44v.py
python3 -Bu os44v/migration44v.py
python3 -Bu os44v/profile44v.py profile-run
python3 -Bu os44v/live44v.py live-run
python3 -Bu os44v/requests44v.py
python3 -Bu os44v/pair44v.py pair-run
python3 -Bu os44v/recovery44v.py
python3 -Bu os44v/interactive44v.py interactive-run
python3 -Bu os44v/guard44v.py
python3 -Bu os44v/ceiling44v.py
python3 -Bu os44v/integrity44v.py
python3 -Bu os44v/readback44v.py
python3 -Bu os44v/direct44v.py direct-run
python3 -Bu os44v/large44v.py large-run
for mode in book disk images bad
do
  python3 -Bu os44v/regression44v.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44v/check44v.py r12.der r13.der
python3 -Bu os44v/verify44v.py public-run
python3 -Bu os44v/open44v.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44v.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44v.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44v/sitecheck44v.py
python3 -Bu os44v/interop44v.py
python3 -Bu os44v/jobcheck44v.py
python3 -Bu os44v/valuecheck44v.py
python3 -Bu os44v/eventcheck44v.py
python3 -Bu os44v/stylecheck44v.py
python3 -Bu os44v/oracle44v.py --matrix --strict
python3 -Bu os44v/compare44v.py --matrix --strict
```
