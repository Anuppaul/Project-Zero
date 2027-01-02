# Zero Browser v24 · R44-X

[VM evidence](../research/R44-X.md) · [Signed browser](browser.pzapp) · [SHA-256 manifest](SHA256SUMS) · [v23](../os44w/README.md)

## Upload from page JavaScript

[![Zero OS guest showing 7,840 of 49,157 bytes sent](sending.png)](sending.png)

Give the browser network permission and serve this page over HTTPS. Have the same host accept a POST at `/put` and return a nonempty HTTP 200 text response.

```html
<body>
<p id="preview">Reading</p><p id="bytes">0</p><p id="state">Sending</p>
<script>
const data=new Blob(["ABC",new Uint8Array([0,13,10,255])]);
const file=new File([data],"ticket.bin",{type:"application/octet-stream"});
const head=file.slice(0,3);
const reader=new FileReader();
reader.onload=(e)=>{document.getElementById("preview").textContent=e.target.result;};
reader.readAsText(head);
const xhr=new XMLHttpRequest();
xhr.open("POST","/put",true);
xhr.upload.addEventListener("progress",(e)=>{
  document.getElementById("bytes").textContent=e.loaded;
});
xhr.upload.onload=()=>{document.getElementById("state").textContent="Waiting for receipt";};
xhr.onload=()=>{document.getElementById("state").textContent=xhr.responseText;};
xhr.onerror=()=>{document.getElementById("state").textContent="Upload failed";};
xhr.send(file);
</script></body>
```

The [larger test page](xhrtest44x.py) sends 49,157 bytes. Compare [the completed upload](pending.png) with [the server reply](receipt.png). The separate [dispatch test](xcontrol44x.py) exercises [GET, multipart POST, abort and error handling](dispatch.png).

### Supported script operations

- [File and Blob](blob44x.py) accept up to 60 parts including strings, existing objects and inline Uint8Array literals. Use a named binding for the result. Read `size` and `type`, plus File `name` and `lastModified`. Supplied timestamps use 32-bit numbers and default to zero. MIME strings accept up to 127 printable ASCII bytes. Slices use byte offsets and support negative indices. Use `blob.text().then(...)` for UTF-8 text.
- [FileReader and XMLHttpRequest](xhr44x.py) share 16 object records per document. FileReader queues `readAsText` and publishes `result` on completion. Scripts can use page-created bytes. The desktop picker grant remains with the native form path. There is no script-visible FileList, arbitrary disk read, general charset conversion, stream, ArrayBuffer or data URL reader.
- Use asynchronous `open` with uppercase GET or POST and a root-relative same-host path. Use `send()` for GET. For POST use a string, named File, Blob or FormData. The [network pump](pump44x.py) yields during transmission. `abort()` signals cancellation. The request exposes `readyState`, `status`, `responseText` and text `response`.
- Assign a handler or use `addEventListener` with an inline block. The upload target supports progress and load. Progress includes `loaded`, `total` and `lengthComputable`. Counts include multipart framing where present and exclude HTTP headers. Updates can be batched. The request supports load, error, abort, loadend and terminal readystatechange. Each event has one handler slot. The supported path skips intermediate header and loading notifications.
- The current transport accepts HTTP 200 text responses. A 503 enters the error callback with status zero. Other HTTP statuses, configurable request headers, synchronous XHR, arbitrary response types and full browser event semantics remain open.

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

The [control renderer](controls44x.py) assigns a separate action to a file input. The [native form handler](input44x.py) accepts one named file control inside a POST form with the multipart encoding. Use a quoted root-relative action, or omit the action for the current page. Fields before and after the file are sent in document order. Use typed text and quoted hidden values of at most 47 bytes each. Keep field names within 40 printable ASCII bytes without quotes or backslashes. The form path rejects a second file control, a separate authority and unsupported methods. It does not implement all successful-control rules, client validation or a script-visible FileList.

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

The [multipart encoder](formdata44x.py) supports the empty constructor and append, set, delete, get, getAll and has. To mix binary data with text, use `data.append("trip",file)` or `data.set("trip",blob,"map.bin")`. Queueing a POST freezes field order, payload and boundary. The delete above affects subsequent reads. Let Fetch or XHR set the multipart header. Names containing controls or double quotes are refused during encoding. FormData from a DOM form and entry iterators remain open.

[![Two files and the HTTPS destination in the Zero OS address bar](selected.png)](selected.png)

## Send files without an HTML form

1. Grant network access and open a receiving HTTPS page. It must accept multipart POST at the current path, with one field named `file` per selection. Use disposable data.
2. Press **O** in the browser, **V** in Files, then select a dense file and press **A**. Repeat **O**, **V**, selection and **A** to add a file. The volume's **O** action still opens HTML.
3. Read the filenames and destination in the address bar. Press **Y** once to send the group or **Esc** to discard it. During transfer, **Esc** stops further delivery. The server may already have received bytes.
4. Keep this document open. The guest can process clicks and independent requests while the upload runs. The address bar reports completion for a supported HTTP 200 text or JSON reply. The response does not replace the page.

[![The page received a separate service response while the upload reply was held](working.png)](working.png)

The [resident picker](access44x.py) holds four selection slots. The combined confirmation, including the destination, must fit in 45 bytes. Long names reduce the usable count. Each name uses up to 19 ASCII letters, digits, periods, underscores or hyphens. The [browser](attach44x.py) accepts nonempty files up to 1 GiB each, subject to volume capacity and a 32-bit aggregate length including framing. The [VM run](multi.log) covers two files of 65,539 and 12,345 bytes. The per-request timestamp separator has no payload collision scan. This shortcut targets the current page. Persistent background tasks and resumable transfer remain open.

See [completion](sent.png), [cancellation](cancel.log), [single file](diskpost.log), [1 MiB page upload](upload.png) and [recovered profile](recovered.png).

## Reassign script variables

The [script runtime](js44x.py) supports replacing mutable strings, booleans and null values in its declaration subset. Reassigning a variable after queueing a request leaves earlier POST snapshots intact. See [the script comparisons](sitecheck.log) and [the simultaneous POST test](parallel.log).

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

The [request parser](site44x.py) accepts a quoted relative or root-relative URL and ordered options. A body can also be a string or the result of JSON.stringify. For JSON, put `headers:{"Content-Type":"application/json"}` between method and body. Omit body for an empty POST. Forms send named text inputs as application/x-www-form-urlencoded. The [writer](upload44x.py) sends a prefix together with the handshake, then continues headers and body across TLS records. It yields between groups of up to 16 records and retries when the device is busy.

## Persistent state

- Set a host-only cookie with `document.cookie="view=Blue; Path=/; Secure; Max-Age=3600"`. Without a lifetime it belongs to the current window. The [clock and expiry logic](calendar44x.py) accepts integer Max-Age and a fixed GMT date such as `Wed, 21 Jan 2037 07:28:00 GMT`. Max-Age takes precedence, caps positive durations at 400 days and removes the row on a nonpositive duration. Expiry depends on the guest RTC. The working calendar covers 2000–2099.
- Server-set HttpOnly rows remain hidden from scripts and cannot be replaced by them. Path must be / or default to / on a top-level path. Domain and other paths are refused. Strict and Lax tokens are accepted within this same-host profile. It has no general cross-site cookie policy.
- Both [storage areas](storage44x.py) provide length, key(index), getItem, setItem, removeItem and clear. Records share a byte quota per area. Removal compacts the area. A replacement that cannot fit leaves the previous value intact. Replacing a key can change enumeration order.
- The [supervisor](extent44x.py) alternates between two 96 KiB banks and commits each accepted local change separately. A subsequent script failure cannot undo it. If both new banks are blank, the [importer](legacy44x.py) reads the newest valid v20 profile, including persistent cookies. If that area is also blank it checks v19 localStorage. Old banks stay intact. The next persistent mutation writes the new format. Session storage and session cookies end with the window.
- Only use disposable data. One profile shares two plaintext, checksummed banks. An older valid bank may restore earlier values, including cookies. The browser checks their expiry at use. There is no profile encryption, authenticated disk state or profile rollback prevention.

## Resource limits

| Resource | v24 |
|---|---|
| Simultaneous HTTPS | 16 TCP rings under one revocable grant, 17 job slots shared with timers and callbacks |
| [Network memory](dual44x.py) | 96 private RW/NX pages per index through the highest active index, 6 MiB at peak |
| Script FormData | Up to 60 ordered name/value pairs per object. Text and snapshots share the 384 KiB document arena. |
| String POST | Up to 15 immutable string spans, 8 KiB header workspace, 490 payload bytes per continuation record |
| Buffered Fetch body and response headers | 192 KiB and 32 KiB |
| Long strings and response values | 384 KiB shared per document. Reusing spans can send more bytes than the arena holds |
| Web Storage | 90,076 bytes per area including 72 bytes per row plus key and value bytes |
| Cookie jar | 15 rows across hosts, 60-byte name and 300-byte value |
| Origin | Normalized host up to 62 bytes, HTTPS on the service's fixed port |
| Active heap and signed executable mapping | 2,048 records and 312 KiB |

Admission remains bounded. A freed lower index is reusable immediately. Memory above the last active index returns to the supervisor. Named async function bodies are limited to 936 bytes. The inline Fetch shortcut assembles text spans. Use a named Blob for binary data. General binary streams, cross-origin Fetch, HTTP/2, IndexedDB and full ECMAScript remain outside this profile.

Runtime instructions are hand-written x86-64 bytes. Python places byte sequences, resolves labels, signs packages and runs external tests. The release retains the managed public transport. Direct TLS fixtures use independent disposable signatures.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures. Run the commands sequentially with adequate temporary disk space. Set TMPDIR to a short disk-backed path when the default temporary filesystem is small.

```sh
(cd os44x && sha256sum -c SHA256SUMS)
python3 -Bu os44x/sign44x.py
python3 -Bu os44x/evidence44x.py
python3 -Bu os44x/xhrtest44x.py xhr-run
python3 -Bu os44x/xcontrol44x.py control-run
python3 -Bu os44x/packet44x.py
python3 -Bu os44x/script44x.py
python3 -Bu os44x/actions44x.py
python3 -Bu os44x/visits44x.py
python3 -Bu os44x/audit44x.py
python3 -Bu os44x/wire44x.py
python3 -Bu os44x/scale44x.py scale-run
python3 -Bu os44x/scale44x.py queue-run --queue
python3 -Bu os44x/forms44x.py form-run
python3 -Bu os44x/multi44x.py multi-run
python3 -Bu os44x/multi44x.py group-run --form
python3 -Bu os44x/cancel44x.py cancel-run
python3 -Bu os44x/diskpost44x.py disk-upload-run
python3 -Bu os44x/upgrade44x.py
python3 -Bu os44x/transfer44x.py upload-run
python3 -Bu os44x/parallel44x.py
python3 -Bu os44x/migration44x.py
python3 -Bu os44x/profile44x.py profile-run
python3 -Bu os44x/live44x.py live-run
python3 -Bu os44x/requests44x.py
python3 -Bu os44x/pair44x.py pair-run
python3 -Bu os44x/recovery44x.py
python3 -Bu os44x/interactive44x.py interactive-run
python3 -Bu os44x/guard44x.py
python3 -Bu os44x/ceiling44x.py
python3 -Bu os44x/integrity44x.py
python3 -Bu os44x/readback44x.py
python3 -Bu os44x/direct44x.py direct-run
python3 -Bu os44x/large44x.py large-run
for mode in book disk images bad
do
  python3 -Bu os44x/regression44x.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44x/check44x.py r12.der r13.der
python3 -Bu os44x/verify44x.py public-run
python3 -Bu os44x/open44x.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44x.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44x.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44x/apicheck44x.py
python3 -Bu os44x/formcheck44x.py
python3 -Bu os44x/sitecheck44x.py
python3 -Bu os44x/interop44x.py
python3 -Bu os44x/jobcheck44x.py
python3 -Bu os44x/valuecheck44x.py
python3 -Bu os44x/eventcheck44x.py
python3 -Bu os44x/stylecheck44x.py
python3 -Bu os44x/oracle44x.py --matrix --strict
python3 -Bu os44x/compare44x.py --matrix --strict
```
