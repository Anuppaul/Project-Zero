# Zero Browser v23 · R44-W

[VM evidence](../research/R44-W.md) · [Signed browser](browser.pzapp) · [SHA-256 manifest](SHA256SUMS) · [v22](../os44v/README.md)

## Upload from a web page

[![The address bar shows file progress in the Zero OS guest](progress.png)](progress.png)

Open an HTTPS page with a multipart form. Enter any text before choosing a file. Click **Choose file** or the form submit button, press **V** to mount Files and **A** on a dense file. Review the filenames and host/path in the browser. **Y** submits immediately. **Esc** cancels. For a control with `multiple`, **O** returns to Files to add a selection. The same confirmation limits apply as for the Files shortcut.

```html
<form method="POST" action="/upload" enctype="multipart/form-data">
  <input name="trip" placeholder="Trip code">
  <input type="file" name="ticket">
  <input type="hidden" name="region" value="East">
  <button>Submit ticket</button>
</form>
```

The [control renderer](controls44w.py) assigns a separate action to a file input. The [native form handler](input44w.py) accepts one named file control inside a POST form with the multipart encoding. Use a quoted root-relative action, or omit the action for the current page. Fields before and after the file are sent in document order. Use typed text and quoted hidden values of at most 47 bytes each. Keep field names within 40 printable ASCII bytes without quotes or backslashes. The form path rejects a second file control, a separate authority and unsupported methods. It does not implement all successful-control rules, client validation or a script-visible FileList.

The percentage counts selected file bytes in complete slices accepted by the network driver. It excludes HTTP framing and text fields. 100% can precede the server response. Only the separate completion message indicates the browser accepted a response. Keep the document open. See the [test page](form.png), [confirmation](review.png), [guest and peer checks](forms.log) and [script response](note.png).

## Send FormData from JavaScript

```html
<body><p id="result">Waiting</p>
<script>
const data=new FormData();
data.append("trip","A1");
data.append("city","East");
data.append("trip","B2");
data.set("city","Kolkata");
fetch("/note",{method:"POST",body:data}).then(r=>r.text()).then(t=>{
  document.getElementById("result").textContent=t;
});
data.delete("trip");
</script></body>
```

The [native implementation](formdata44w.py) supports the empty constructor and append, set, delete, get, getAll and has for scalar entries. Queueing a POST freezes the ordered body and its boundary. The delete above affects subsequent reads. Use a named FormData binding and let Fetch set the multipart header. Names containing controls or a double quote are refused during encoding. The HTML picker handles binary files separately. Constructing FormData from a DOM form, attaching File or Blob objects from scripts, enumerating entries and XMLHttpRequest progress events remain outside this subset.

[![Two files and the HTTPS destination in the Zero OS address bar](selected.png)](selected.png)

## Send files without an HTML form

1. Grant network access and open a receiving HTTPS page. It must accept multipart POST at the current path, with one field named `file` per selection. Use disposable data.
2. Press **O** in the browser, **V** in Files, then select a dense file and press **A**. Repeat **O**, **V**, selection and **A** to add a file. The volume's **O** action still opens HTML.
3. Read the filenames and destination in the address bar. Press **Y** once to send the group or **Esc** to discard it. During transfer, **Esc** stops further delivery. The server may already have received bytes.
4. Keep this document open. The guest can process clicks and independent requests while the upload runs. The address bar reports completion for a supported HTTP 200 text or JSON reply. The response does not replace the page.

[![The page received a separate service response while the upload reply was held](working.png)](working.png)

The [resident picker](access44w.py) holds four selection slots. The combined confirmation, including the destination, must fit in 45 bytes. Long names reduce the usable count. Each name uses up to 19 ASCII letters, digits, periods, underscores or hyphens. The [browser](attach44w.py) accepts nonempty files up to 1 GiB each, subject to volume capacity and a 32-bit aggregate length including framing. The [VM run](multi.log) covers two files of 65,539 and 12,345 bytes. The per-request timestamp separator has no payload collision scan. This shortcut targets the current page. Persistent background tasks and resumable transfer remain open.

See [completion](sent.png), [cancellation](cancel.log), [single file](diskpost.log), [1 MiB page upload](upload.png) and [recovered profile](recovered.png).

## Reassign script variables

The [script runtime](js44w.py) supports replacing mutable strings, booleans and null values in its declaration subset. Reassigning a variable after queueing a request leaves earlier POST snapshots intact. See [the script comparisons](sitecheck.log) and [the simultaneous POST test](parallel.log).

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

The [request parser](site44w.py) accepts a quoted relative or root-relative URL and ordered options. A body can also be a string or the result of JSON.stringify. For JSON, put `headers:{"Content-Type":"application/json"}` between method and body. Omit body for an empty POST. Forms send named text inputs as application/x-www-form-urlencoded. The [writer](upload44w.py) sends a prefix together with the handshake, then continues headers and body across TLS records. It yields between groups of up to 16 records and retries when the device is busy.

## Persistent state

- Set a host-only cookie with `document.cookie="view=Blue; Path=/; Secure; Max-Age=3600"`. Without a lifetime it belongs to the current window. The [clock and expiry logic](calendar44w.py) accepts integer Max-Age and a fixed GMT date such as `Wed, 21 Jan 2037 07:28:00 GMT`. Max-Age takes precedence, caps positive durations at 400 days and removes the row on a nonpositive duration. Expiry depends on the guest RTC. The working calendar covers 2000–2099.
- Server-set HttpOnly rows remain hidden from scripts and cannot be replaced by them. Path must be / or default to / on a top-level path. Domain and other paths are refused. Strict and Lax tokens are accepted within this same-host profile. It has no general cross-site cookie policy.
- Both [storage areas](storage44w.py) provide length, key(index), getItem, setItem, removeItem and clear. Records share a byte quota per area. Removal compacts the area. A replacement that cannot fit leaves the previous value intact. Replacing a key can change enumeration order.
- The [supervisor](extent44w.py) alternates between two 96 KiB banks and commits each accepted local change separately. A subsequent script failure cannot undo it. If both new banks are blank, the [importer](legacy44w.py) reads the newest valid v20 profile, including persistent cookies. If that area is also blank it checks v19 localStorage. Old banks stay intact. The next persistent mutation writes the new format. Session storage and session cookies end with the window.
- Only use disposable data. One profile shares two plaintext, checksummed banks. An older valid bank may restore earlier values, including cookies. The browser checks their expiry at use. There is no profile encryption, authenticated disk state or profile rollback prevention.

## Resource limits

| Resource | v23 |
|---|---|
| Simultaneous HTTPS | 16 TCP rings under one revocable grant, 17 job slots shared with timers and callbacks |
| [Network memory](dual44w.py) | 96 private RW/NX pages per index through the highest active index, 6 MiB at peak |
| Script FormData | Up to 60 ordered name/value pairs per object. Text and snapshots share the 384 KiB document arena. |
| String POST | Up to 15 immutable string spans, 8 KiB header workspace, 490 payload bytes per continuation record |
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
(cd os44w && sha256sum -c SHA256SUMS)
python3 -Bu os44w/sign44w.py
python3 -Bu os44w/evidence44w.py
python3 -Bu os44w/packet44w.py
python3 -Bu os44w/script44w.py
python3 -Bu os44w/actions44w.py
python3 -Bu os44w/visits44w.py
python3 -Bu os44w/audit44w.py
python3 -Bu os44w/wire44w.py
python3 -Bu os44w/scale44w.py scale-run
python3 -Bu os44w/scale44w.py queue-run --queue
python3 -Bu os44w/forms44w.py form-run
python3 -Bu os44w/multi44w.py multi-run
python3 -Bu os44w/multi44w.py group-run --form
python3 -Bu os44w/cancel44w.py cancel-run
python3 -Bu os44w/diskpost44w.py disk-upload-run
python3 -Bu os44w/upgrade44w.py
python3 -Bu os44w/transfer44w.py upload-run
python3 -Bu os44w/parallel44w.py
python3 -Bu os44w/migration44w.py
python3 -Bu os44w/profile44w.py profile-run
python3 -Bu os44w/live44w.py live-run
python3 -Bu os44w/requests44w.py
python3 -Bu os44w/pair44w.py pair-run
python3 -Bu os44w/recovery44w.py
python3 -Bu os44w/interactive44w.py interactive-run
python3 -Bu os44w/guard44w.py
python3 -Bu os44w/ceiling44w.py
python3 -Bu os44w/integrity44w.py
python3 -Bu os44w/readback44w.py
python3 -Bu os44w/direct44w.py direct-run
python3 -Bu os44w/large44w.py large-run
for mode in book disk images bad
do
  python3 -Bu os44w/regression44w.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44w/check44w.py r12.der r13.der
python3 -Bu os44w/verify44w.py public-run
python3 -Bu os44w/open44w.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44w.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44w.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44w/formcheck44w.py
python3 -Bu os44w/sitecheck44w.py
python3 -Bu os44w/interop44w.py
python3 -Bu os44w/jobcheck44w.py
python3 -Bu os44w/valuecheck44w.py
python3 -Bu os44w/eventcheck44w.py
python3 -Bu os44w/stylecheck44w.py
python3 -Bu os44w/oracle44w.py --matrix --strict
python3 -Bu os44w/compare44w.py --matrix --strict
```
