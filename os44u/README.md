# Zero Browser v21 · R44-U

[VM evidence](../research/R44-U.md) · [Signed browser](browser.pzapp) · [SHA-256 manifest](SHA256SUMS) · [v20](../os44t/README.md)

[![Native upload confirmation in the Zero OS browser address bar](permission.png)](permission.png)

## Send a file from the native volume

The [Files picker](access44u.py) lets a user select one file for a foreground POST. The endpoint is the current HTTPS page. It should accept a multipart field named `file` and return an HTML response. Use disposable test data.

1. Grant network access and visit the receiving page. Wait for pending jobs to finish.
2. With the browser focused, press **O** for Files, then **V** to open the volume. Select a dense file and press **A** to attach. The existing **O** action in the volume still opens HTML.
3. Review the filename and destination in the address bar. **Y** confirms the upload. **Esc** cancels it. Reopen Files for each new transfer.

The [guest code](attach44u.py) reads through an instance-bound ticket after confirmation. It takes 2 KiB slices from verified 32 KiB PZFS windows, passes them through the TLS record writer and releases the ticket before the closing boundary. The test used a 65,539-byte binary file with a three-byte tail. See [the response](delivered.png) and [the server checks](diskpost.log).

This command supports one nonempty file, up to 19 filename bytes drawn from ASCII letters, digits, period, underscore and hyphen. The combined confirmation must fit in 45 bytes including the prompt text. The size check allows up to 1 GiB subject to the mounted volume and transport. Only the measured size above has been qualified for file upload. The UI waits during transfer. There is no arbitrary page-driven file selection, multi-file form or background file upload. The multipart separator uses a per-request timestamp. The sender does not scan the entire file for separator collisions.

[![Zero OS after the private HTTPS service received the upload](upload.png)](upload.png)

The [test page](transfer44u.py) downloads a 131,071-byte text block and submits eight references to that block plus eight final bytes. The server checks the 1 MiB request byte for byte. The screenshot shows the guest displaying the reply. The [profile test](profile44u.py) separately checks [booking](booking.png), [reboot](persisted.png) and [recovery](recovered.png) with synthetic data.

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

The [request parser](site44u.py) accepts a quoted relative or root-relative URL and ordered options. A body can also be a string or the result of JSON.stringify. For JSON, put `headers:{"Content-Type":"application/json"}` between method and body. Omit body for an empty POST. Forms send named text inputs as application/x-www-form-urlencoded. The [writer](upload44u.py) sends a prefix together with the handshake, then continues headers and body across TLS records. It yields between groups of up to 16 records and retries when the device is busy.

## Persistent state

- Set a host-only cookie with `document.cookie="view=Blue; Path=/; Secure; Max-Age=3600"`. Without a lifetime it belongs to the current window. The [clock and expiry logic](calendar44u.py) accepts integer Max-Age and a fixed GMT date such as `Wed, 21 Jan 2037 07:28:00 GMT`. Max-Age takes precedence, caps positive durations at 400 days and removes the row on a nonpositive duration. Expiry depends on the guest RTC. The working calendar covers 2000–2099.
- Server-set HttpOnly rows remain hidden from scripts and cannot be replaced by them. Path must be / or default to / on a top-level path. Domain and other paths are refused. Strict and Lax tokens are accepted within this same-host profile. It has no general cross-site cookie policy.
- Both [storage areas](storage44u.py) provide length, key(index), getItem, setItem, removeItem and clear. Records share a byte quota per area. Removal compacts the area. A replacement that cannot fit leaves the previous value intact. Replacing a key can change enumeration order.
- The [supervisor](extent44u.py) alternates between two 96 KiB banks and commits each accepted local change separately. A subsequent script failure cannot undo it. If both new banks are blank, the [importer](legacy44u.py) reads the newest valid v20 profile, including persistent cookies. If that area is also blank it checks v19 localStorage. Old banks stay intact. The next persistent mutation writes the new format. Session storage and session cookies end with the window.
- Only use disposable data. One profile shares two plaintext, checksummed banks. An older valid bank may restore earlier values, including cookies. The browser checks their expiry at use. There is no profile encryption, authenticated disk state or profile rollback prevention.

## Resource limits

| Resource | v21 |
|---|---|
| Simultaneous HTTPS | 16 TCP rings under one revocable grant, 17 job slots shared with timers and callbacks |
| [Network memory](dual44u.py) | 96 private RW/NX pages per index through the highest active index, 6 MiB at peak |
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
(cd os44u && sha256sum -c SHA256SUMS)
python3 -Bu os44u/sign44u.py
python3 -Bu os44u/evidence44u.py
python3 -Bu os44u/packet44u.py
python3 -Bu os44u/script44u.py
python3 -Bu os44u/actions44u.py
python3 -Bu os44u/visits44u.py
python3 -Bu os44u/audit44u.py
python3 -Bu os44u/wire44u.py
python3 -Bu os44u/scale44u.py scale-run
python3 -Bu os44u/scale44u.py queue-run --queue
python3 -Bu os44u/diskpost44u.py disk-upload-run
python3 -Bu os44u/upgrade44u.py
python3 -Bu os44u/transfer44u.py upload-run
python3 -Bu os44u/parallel44u.py
python3 -Bu os44u/migration44u.py
python3 -Bu os44u/profile44u.py profile-run
python3 -Bu os44u/live44u.py live-run
python3 -Bu os44u/requests44u.py
python3 -Bu os44u/pair44u.py pair-run
python3 -Bu os44u/recovery44u.py
python3 -Bu os44u/interactive44u.py interactive-run
python3 -Bu os44u/guard44u.py
python3 -Bu os44u/ceiling44u.py
python3 -Bu os44u/integrity44u.py
python3 -Bu os44u/readback44u.py
python3 -Bu os44u/direct44u.py direct-run
python3 -Bu os44u/large44u.py large-run
for mode in book disk images bad
do
  python3 -Bu os44u/regression44u.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44u/check44u.py r12.der r13.der
python3 -Bu os44u/verify44u.py public-run
python3 -Bu os44u/open44u.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44u.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44u.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44u/sitecheck44u.py
python3 -Bu os44u/interop44u.py
python3 -Bu os44u/jobcheck44u.py
python3 -Bu os44u/valuecheck44u.py
python3 -Bu os44u/eventcheck44u.py
python3 -Bu os44u/stylecheck44u.py
python3 -Bu os44u/oracle44u.py --matrix --strict
python3 -Bu os44u/compare44u.py --matrix --strict
```
