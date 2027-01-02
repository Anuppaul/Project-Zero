# Zero Browser v25 · R44-Y

[VM evidence](../research/R44-Y.md) · [Signed browser](browser.pzapp) · [SHA-256 manifest](SHA256SUMS) · [v24](../os44x/README.md)

## Read a typed HTTPS response

[![Zero OS displaying an ArrayBuffer octet and nested JSON](typed.png)](typed.png)

This example expects an HTTPS page with network permission and a binary response at `/map`.

```html
<body><p id="result">Loading</p><script>
const req=new XMLHttpRequest();
req.open("GET","/map");
req.responseType="arraybuffer";
req.onload=()=>{
  const bytes=new Uint8Array(req.response);
  document.getElementById("result").textContent=bytes.byteLength;
};
req.onerror=()=>{document.getElementById("result").textContent="Unavailable";};
req.send();
</script></body>
```

The [response converter](response44y.py) supports all six values on the tested HTTP 200 path. See the [guest page](typed44y.py) and [trace](typed.log).

| responseType | Read through response |
|---|---|
| Empty string or text | Text, also available through responseText |
| json | Native value decoded by the existing JSON interpreter. Invalid syntax returns null. |
| arraybuffer | Mutable binary bytes accessible through Uint8Array |
| blob | Byte sequence with the received MIME type |
| document | Detached tree for recognized HTML or XML media types. Use node traversal and querySelector. |

The detached tree uses the existing HTML parser. It shares the document node quota and runs no scripts. General XML semantics, malformed-input recovery and full browser DOM conformance remain open. The transport still expects nonempty HTTP 200 responses for ordinary requests. Text uses the existing limited safe character projection. A 503 enters the error path.

### ArrayBuffer and typed bytes

[Native byte operations](binary44y.py) include zero-initialized allocation, byteLength, signed slice bounds and Uint8Array views of an entire buffer. A view shares writes with other views of the same buffer. A slice is an independent copy. Use named bindings for binary Fetch and XHR bodies. The queue copies their bytes at send time. Blob and File accept buffers and views as parts. Use `blob.arrayBuffer().then(...)`, `await blob.arrayBuffer()` in a named async function or `reader.readAsArrayBuffer(file)`. See [offline comparisons](binarycheck.log). Partial views, DataView, transferable buffers and the full typed-array method family remain open.

### FileList and user consent

Add a unique quoted ID to the named file input of a supported multipart form. Use a short destination. In the confirmation bar **Y send** authorizes only the upload. **S send+JS** also permits the page to read the files after successful delivery. Press **Esc** to cancel. The full prompt including filenames and destination must fit in 45 bytes. An overlong prompt is refused. Check the [approval screen](consent.png), [in-flight progress](sharing.png) and [page result](selection.png).

```js
const input=document.getElementById("ticket");
const files=input.files;
const n=files.length;
```

After a shared upload, read the first File with `files.item(0)` or `files[0]`. Each access to the control returns its current approved snapshot. Earlier snapshots keep their own bytes. The [selection code](selection44y.py) indexes the last shared control by ID, supports up to four entries and reserves up to 320 KiB of file bytes subject to available arena space. Copies and queued bodies consume additional space. No script receives the OS read handle. This profile does not implement a live FileList or an input change event before submission. See [the VM test](picked.log) and [four-file checks](listcheck.log).

### Cross-origin access

For XHR use a complete HTTPS URL with a path. For a buffered Fetch GET use `fetch("https://www.atlas.test/read",{mode:"cors"})`. The [origin checks](cors44y.py) withhold cookies and require one exact Access-Control-Allow-Origin value or a wildcard. The [two-host experiment](cross.log) includes missing, wrong and duplicate fields. The [preflight experiment](permit.log) shows two OPTIONS requests and a single permitted POST. The peer withholds permission for the other body.

Binary Blob POSTs and POSTs with upload listeners negotiate permission first. The tested OPTIONS response is HTTP 204 with a single POST method and, for Blob, a single content-type header grant. Cross-origin credentials, arbitrary headers, preflight caching, general method lists, custom ports, redirects and cross-origin streaming are outside this profile. The lab uses two DNS names on one private peer. The [guest policy screen](origins.png) and [preflight screen](preflight.png) show actual page callbacks.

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

The [larger test page](xhrtest44y.py) sends 49,157 bytes. Compare [the completed upload](pending.png) with [the server reply](receipt.png). The separate [dispatch test](xcontrol44y.py) exercises [GET, multipart POST, abort and error handling](dispatch.png).

### Supported script operations

- [File and Blob](blob44y.py) accept up to 60 parts including strings, existing objects and inline Uint8Array literals. Use a named binding for the result. Read `size` and `type`, plus File `name` and `lastModified`. Supplied timestamps use 32-bit numbers and default to zero. MIME strings accept up to 127 printable ASCII bytes. Slices use byte offsets and support negative indices. Use `blob.text().then(...)` for UTF-8 text.
- [FileReader and XMLHttpRequest](xhr44y.py) share 16 object records per document. FileReader queues `readAsText` and publishes `result` on completion. Scripts can use page-created bytes. The desktop picker grant remains with the native form path. The optional FileList snapshot requires the separate S confirmation described above. General charset conversion, streams and data URL readers remain open.
- Use asynchronous `open` with uppercase GET or POST and a root-relative same-host path or an absolute HTTPS URL for CORS. Use `send()` for GET. For POST use a string, named File, Blob or FormData. The [network pump](pump44y.py) yields during transmission. `abort()` signals cancellation. The request exposes `readyState`, `status`, `responseText` and typed `response`.
- Assign a handler or use `addEventListener` with an inline block. The upload target supports progress and load. Progress includes `loaded`, `total` and `lengthComputable`. Counts include multipart framing where present and exclude HTTP headers. Updates can be batched. The request supports load, error, abort, loadend and terminal readystatechange. Each event has one handler slot. The supported path skips intermediate header and loading notifications.
- The current transport accepts HTTP 200 text responses. A 503 enters the error callback with status zero. Other HTTP statuses, configurable request headers, synchronous XHR and full browser event semantics remain open.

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

The [control renderer](controls44y.py) assigns a separate action to a file input. The [native form handler](input44y.py) accepts one named file control inside a POST form with the multipart encoding. Use a quoted root-relative action, or omit the action for the current page. Fields before and after the file are sent in document order. Use typed text and quoted hidden values of at most 47 bytes each. Keep field names within 40 printable ASCII bytes without quotes or backslashes. The form path rejects a second file control, a separate authority and unsupported methods. Successful-control rules and client validation are incomplete.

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

The [multipart encoder](formdata44y.py) supports the empty constructor and append, set, delete, get, getAll and has. To mix binary data with text, use `data.append("trip",file)` or `data.set("trip",blob,"map.bin")`. Queueing a POST freezes field order, payload and boundary. The delete above affects subsequent reads. Let Fetch or XHR set the multipart header. Names containing controls or double quotes are refused during encoding. FormData from a DOM form and entry iterators remain open.

[![Two files and the HTTPS destination in the Zero OS address bar](selected.png)](selected.png)

## Send files without an HTML form

1. Grant network access and open a receiving HTTPS page. It must accept multipart POST at the current path, with one field named `file` per selection. Use disposable data.
2. Press **O** in the browser, **V** in Files, then select a dense file and press **A**. Repeat **O**, **V**, selection and **A** to add a file. The volume's **O** action still opens HTML.
3. Read the filenames and destination in the address bar. Press **Y** once to send the group or **Esc** to discard it. During transfer, **Esc** stops further delivery. The server may already have received bytes.
4. Keep this document open. The guest can process clicks and independent requests while the upload runs. The address bar reports completion for a supported HTTP 200 text or JSON reply. The response does not replace the page.

[![The page received a separate service response while the upload reply was held](working.png)](working.png)

The [resident picker](access44y.py) holds four selection slots. The combined confirmation, including the destination, must fit in 45 bytes. Long names reduce the usable count. Each name uses up to 19 ASCII letters, digits, periods, underscores or hyphens. The [browser](attach44y.py) accepts nonempty files up to 1 GiB each, subject to volume capacity and a 32-bit aggregate length including framing. The [VM run](multi.log) covers two files of 65,539 and 12,345 bytes. The per-request timestamp separator has no payload collision scan. This shortcut targets the current page. Persistent background tasks and resumable transfer remain open.

See [completion](sent.png), [cancellation](cancel.log), [single file](diskpost.log), [1 MiB page upload](upload.png) and [recovered profile](recovered.png).

## Reassign script variables

The [script runtime](js44y.py) supports replacing mutable strings, booleans and null values in its declaration subset. Reassigning a variable after queueing a request leaves earlier POST snapshots intact. See [the script comparisons](sitecheck.log) and [the simultaneous POST test](parallel.log).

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

The [request parser](site44y.py) accepts a quoted relative or root-relative URL and ordered options. A body can also be a string or the result of JSON.stringify. For JSON, put `headers:{"Content-Type":"application/json"}` between method and body. Omit body for an empty POST. Forms send named text inputs as application/x-www-form-urlencoded. The [writer](upload44y.py) sends a prefix together with the handshake, then continues headers and body across TLS records. It yields between groups of up to 16 records and retries when the device is busy.

## Persistent state

- Set a host-only cookie with `document.cookie="view=Blue; Path=/; Secure; Max-Age=3600"`. Without a lifetime it belongs to the current window. The [clock and expiry logic](calendar44y.py) accepts integer Max-Age and a fixed GMT date such as `Wed, 21 Jan 2037 07:28:00 GMT`. Max-Age takes precedence, caps positive durations at 400 days and removes the row on a nonpositive duration. Expiry depends on the guest RTC. The working calendar covers 2000–2099.
- Server-set HttpOnly rows remain hidden from scripts and cannot be replaced by them. Path must be / or default to / on a top-level path. Domain and other paths are refused. Strict and Lax tokens are accepted within this same-host profile. It has no general cross-site cookie policy.
- Both [storage areas](storage44y.py) provide length, key(index), getItem, setItem, removeItem and clear. Records share a byte quota per area. Removal compacts the area. A replacement that cannot fit leaves the previous value intact. Replacing a key can change enumeration order.
- The [supervisor](extent44y.py) alternates between two 96 KiB banks and commits each accepted local change separately. A subsequent script failure cannot undo it. If both new banks are blank, the [importer](legacy44y.py) reads the newest valid v20 profile, including persistent cookies. If that area is also blank it checks v19 localStorage. Old banks stay intact. The next persistent mutation writes the new format. Session storage and session cookies end with the window.
- Only use disposable data. One profile shares two plaintext, checksummed banks. An older valid bank may restore earlier values, including cookies. The browser checks their expiry at use. There is no profile encryption, authenticated disk state or profile rollback prevention.

## Resource limits

| Resource | v25 |
|---|---|
| Simultaneous HTTPS | 16 TCP rings under one revocable grant, 17 job slots shared with timers and callbacks |
| [Network memory](dual44y.py) | 96 private RW/NX pages per index through the highest active index, 6 MiB at peak |
| Script FormData | Up to 60 ordered name/value pairs per object. Text and snapshots share the 384 KiB document arena. |
| String POST | Up to 15 immutable string spans, 8 KiB header workspace, 490 payload bytes per continuation record |
| Buffered Fetch body and response headers | 192 KiB and 32 KiB |
| Long strings and response values | 384 KiB shared per document. Reusing spans can send more bytes than the arena holds |
| Web Storage | 90,076 bytes per area including 72 bytes per row plus key and value bytes |
| Cookie jar | 15 rows across hosts, 60-byte name and 300-byte value |
| Origin | Normalized host up to 62 bytes, HTTPS on the service's fixed port |
| Active heap and signed executable mapping | 2,048 records and 312 KiB |

Admission remains bounded. A freed lower index is reusable immediately. Memory above the last active index returns to the supervisor. Named async function bodies are limited to 936 bytes. The inline Fetch shortcut assembles text spans. Use a named Blob for binary data. General binary streams, credentialed CORS, HTTP/2, IndexedDB and full ECMAScript remain outside this profile.

Runtime instructions are hand-written x86-64 bytes. Python places byte sequences, resolves labels, signs packages and runs external tests. The release retains the managed public transport. Direct TLS fixtures use independent disposable signatures.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures. Run the commands sequentially with adequate temporary disk space. Set TMPDIR to a short disk-backed path when the default temporary filesystem is small.

```sh
(cd os44y && sha256sum -c SHA256SUMS)
python3 -Bu os44y/sign44y.py
python3 -Bu os44y/evidence44y.py
python3 -Bu os44y/listcheck44y.py
python3 -Bu os44y/responsecheck44y.py
python3 -Bu os44y/picked44y.py picker-run
python3 -Bu os44y/typed44y.py types-run
python3 -Bu os44y/cross44y.py origins-run
python3 -Bu os44y/permit44y.py preflight-run
python3 -Bu os44y/xhrtest44y.py xhr-run
python3 -Bu os44y/xcontrol44y.py control-run
python3 -Bu os44y/packet44y.py
python3 -Bu os44y/script44y.py
python3 -Bu os44y/actions44y.py
python3 -Bu os44y/visits44y.py
python3 -Bu os44y/audit44y.py
python3 -Bu os44y/wire44y.py
python3 -Bu os44y/scale44y.py scale-run
python3 -Bu os44y/scale44y.py queue-run --queue
python3 -Bu os44y/forms44y.py form-run
python3 -Bu os44y/multi44y.py multi-run
python3 -Bu os44y/multi44y.py group-run --form
python3 -Bu os44y/cancel44y.py cancel-run
python3 -Bu os44y/diskpost44y.py disk-upload-run
python3 -Bu os44y/upgrade44y.py
python3 -Bu os44y/transfer44y.py upload-run
python3 -Bu os44y/parallel44y.py
python3 -Bu os44y/migration44y.py
python3 -Bu os44y/profile44y.py profile-run
python3 -Bu os44y/live44y.py live-run
python3 -Bu os44y/requests44y.py
python3 -Bu os44y/pair44y.py pair-run
python3 -Bu os44y/recovery44y.py
python3 -Bu os44y/interactive44y.py interactive-run
python3 -Bu os44y/guard44y.py
python3 -Bu os44y/ceiling44y.py
python3 -Bu os44y/integrity44y.py
python3 -Bu os44y/readback44y.py
python3 -Bu os44y/direct44y.py direct-run
python3 -Bu os44y/large44y.py large-run
for mode in book disk images bad
do
  python3 -Bu os44y/regression44y.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44y/check44y.py r12.der r13.der
python3 -Bu os44y/verify44y.py public-run
python3 -Bu os44y/open44y.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44y.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44y.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44y/binarycheck44y.py
python3 -Bu os44y/apicheck44y.py
python3 -Bu os44y/formcheck44y.py
python3 -Bu os44y/sitecheck44y.py
python3 -Bu os44y/interop44y.py
python3 -Bu os44y/jobcheck44y.py
python3 -Bu os44y/valuecheck44y.py
python3 -Bu os44y/eventcheck44y.py
python3 -Bu os44y/stylecheck44y.py
python3 -Bu os44y/oracle44y.py --matrix --strict
python3 -Bu os44y/compare44y.py --matrix --strict
```
