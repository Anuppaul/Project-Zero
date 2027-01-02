# Zero Browser v29 · R44-AC

[VM evidence](../research/R44-AC.md) · [Signed browser](browser.pzapp) · [SHA-256 manifest](SHA256SUMS) · [v28](../os44ab/README.md)

## Follow a page across a redirect and resume after reboot

[![A station name recovered after reboot](revalidated.png)](journey.log)

In the [reboot trial](journey44ac.py), open `atlas.test/start`. The server sends a 302 to `/route/home` and a 308 to the sibling `map`. The final page requests `/station`. After a cold guest restart the server returns a 304 with no body for that request. The script displays **Howrah** and **200 OK** using the saved copy.

The [navigation code](navigation44ac.py) accepts the five redirect codes below for ordinary top-level HTTPS GET. The same host, port and network grant apply to every hop. It rebuilds the request for the new path, then publishes the final address. Unsupported targets, POST page redirects and a ninth hop fail. History still has sixteen entries. The error path now clears a pending history selection.

The [disk cache](durable44ac.py) can keep one eligible buffered Fetch result with an ETag. The guest reconstructs the response in fresh document memory and must contact the origin to revalidate it. A saved entry cannot provide an offline page. It does not persist a freshness timer. Entries compete for one slot across hosts, keyed by exact host and path including query. Limits are 31 host bytes, 63 path bytes and 324 bytes shared by the reason phrase, nine selected headers and body. A larger entry can still use the page cache. Conditional replacement can commit an empty slot before writing the new copy. Loss of that copy costs a refetch.

The [stream test](pair44ac.py) consumes 1,049,600 bytes via a writable sink. It reads the last byte of each write with `chunk.at(-1)`. An independent JSON request repaints before the sender releases the rest of the stream. The buffered response limit is 208 KiB. Stream indexing supports in-range integers. General typed array semantics remain open.

**Public compatibility** is limited. The [Google probe](google.log) failed to display either Google address. The [captured frame](www-google-com.png) is the previous local page. A successful TLS transfer alone cannot qualify a website. The built-in text search uses Brave.

## Follow redirects and reuse API responses

The [guest test page](reuse44ac.py) makes seven Fetch calls. The server receives five API requests. Two calls use a fresh response already in document memory. One of the five requests receives a 304 with no body and the page reads the earlier text.

[![Zero OS showing a fresh hit and a revalidated reply](reuse.png)](reuse.png)

### What the page can use

| Operation | Behavior |
|---|---|
| 301, 302 or 303 | Continue at the new path. A buffered POST becomes GET. |
| 307 or 308 | Retain the method and replay a buffered body. |
| Fresh entry | Return the earlier response to a buffered GET without sending a request. |
| Stale entry | Send If-None-Match for an ETag and If-Modified-Since for Last-Modified when available. Each validator is limited to 256 printable ASCII bytes. |
| Conditional 304 | Return the existing status and body with updated fields. A contradictory entity tag fails the request. |
| Changed response | A matching 200 can replace the earlier copy. A POST invalidates the page's cache. |

The [redirect trial](routing.log) checks the request method and exact POST bytes at the final destinations. A chain can follow eight redirects subject to the shared document request budget. Use root paths, simple siblings or absolute HTTPS URLs with an exact matching host. The client refuses a new authority, two Location fields and unsupported URL characters. Cross-origin redirect following, full relative URL resolution, streaming sinks and native file submission are outside this policy. Dependent assets still require 200.

[![Zero Browser after following redirects](routing.png)](routing.png)

The [XHR change test](change44ac.py) reads West twice, posts East to the same resource and then reads East. Its [wire log](change.log) verifies one initial GET, one POST and one unconditional GET.

[![A new XHR read after a POST in Zero OS](change.png)](change.png)

### Reproduce a conditional request

Serve this example over HTTPS with network access enabled. Return a short text response for the first GET of `/dock`, with `Cache-Control: no-cache` and `ETag: "Dock-A"`. On the next GET check for `If-None-Match: "Dock-A"` and send a 304 with the same ETag. The page should show the original body.

```html
<p id="value">Waiting</p>
<script>
async function read(){
  const first=await fetch("/dock");
  const second=await fetch("/dock");
  const text=await second.text();
  document.getElementById("value").textContent=text;
}
read();
</script>
```

The [cache directory](policy44ac.py) holds eight exact path keys including queries and uses 2,816 bytes when allocated. It rotates on replacement. Entries reference immutable response bytes in the shared document arena. Evicting an entry releases its index slot. Payload memory remains in the document arena until the document is replaced. The eight-entry directory is private to a single page. The separate single-entry disk cache is described above.

Cache eligibility is restricted to root-relative, same-origin GETs using buffered Fetch or default and text XHR. Any occupied cookie row bypasses reuse. A single lowercase `max-age=N` directive supports 0 through 86,400 seconds. A single `no-cache` or no directive requires a validator. The guest uses its monotonic timer starting at request dispatch. Other directives, duplicate Cache-Control, Age, Expires, Pragma, Set-Cookie and Vary skip storage. This is a restricted cache policy. Full HTTP age calculation and general directive lists remain open.

## Read server responses

[![Seven XMLHttpRequest results in the Zero OS guest](status.png)](status.png)

A server can return useful data even when an operation fails. In the [XHR test](status44ac.py), a 422 response returns JSON with a count of 37. A chunked 404 returns the text Missing. Both fire `load`. An invalid status line fires `error` with status zero. Check the HTTP status before telling a user that an action succeeded.

```html
<p id="summary">Waiting</p>
<p id="accepted">Waiting</p>
<script>
async function check(){
  const result=await fetch("/create");
  const body=await result.text();
  document.getElementById("summary").textContent=result.status+" "+result.statusText;
  document.getElementById("accepted").textContent=result.ok;
}
check();
</script>
```

Use `result.headers.get("ETag")` for Fetch and `req.getResponseHeader("ETag")` for XHR. Names are case insensitive. The [receive path](reader44ac.py) normalizes Content-Type and transfer coding. It preserves case in the reason phrase and entity tags. The [response record](envelope44ac.py) copies the fields and body into the document arena. Reusing a network slot leaves earlier replies intact. A local response consumed by `await result.text()` or `await result.json()` retains its properties and reports `bodyUsed`. The [Fetch guest trace](outcome.log) covers sequential awaits and concurrent requests.

[![Retained Fetch responses and cross-origin results](outcome.png)](outcome.png)

| Scope | Supported behavior |
|---|---|
| Final HTTP/1.1 API replies | Codes 200–599. The five redirect codes use the policy above. Fetch ok covers 200–299. |
| Body | Empty, Content-Length or chunked in the supported MIME profile. 204, 205 and 304 take the bodyless path. Conditional 304 responses can reuse a stored representation. |
| Readable fields | Cache-Control, Content-Language, Content-Length, Content-Type, Expires, Last-Modified and Pragma. Same-origin replies also allow ETag and Retry-After. |
| Missing or repeated fields | Return null for absent, unlisted or ambiguous values. Set-Cookie stays private. No general header iteration or Access-Control-Expose-Headers expansion. |
| CORS | Preflights still require a permitted 200 or 204. Denied responses stay unavailable to page code. |
| Native upload | A completed transfer requires a 2xx reply for success. [HTTP 503](rejected.log) stops the operation without publishing the requested new FileList. |

These changes apply to buffered script requests. Top-level navigation and dependent assets retain their HTTP 200 profile. The 44-byte response record, strings and body consume the shared arena. General streams, complete Response cloning and arbitrary request headers remain open.

## Review a file before upload

[![Zero OS shows a page reading pass.bin without a form submission](readlist.png)](readlist.png)

An HTTPS page can use a named file input with a unique quoted ID inside the supported multipart form. Pick a file in Zero OS Files and review the filenames and destination in the address bar. **N** advances and **P** goes back. A long message uses consecutive 34-byte sections. Approval requires reaching the last section. **Esc** cancels. The native [review routine](review44ac.py) keeps the complete message separate from the visible bar. The full HTTPS form action can occupy up to 255 bytes including scheme and host.

| Key | Permission | When the page can read the selection |
|---|---|---|
| Y | Submit the form | No new script access |
| S | Submit and share with this document | After successful delivery |
| R | Share with this document without submitting | After the local read completes |

Only inputs with a captured ID offer script access. **R** lets the page read and use those bytes. A page with network permission can subsequently send them through its own requests. Choose **Y** if you only intend to submit to the displayed endpoint. The browser never gives JavaScript the OS file handle.

```html
<form method="POST" action="/submit" enctype="multipart/form-data">
  <input type="file" name="ticket" id="ticket">
</form>
<p id="name">Waiting</p>
<script>
const input=document.getElementById("ticket");
const files=input.files;
document.getElementById("ticket").addEventListener("change",()=>{
  const first=files.item(0);
  document.getElementById("name").textContent=first.name;
});
</script>
```

The [FileList implementation](selection44ac.py) retains a node reference. Both indexed access and `item` use the last successfully approved selection. A retained list can therefore change after approval. A grant for another input empties the previous list. Existing File values keep their copied bytes for the lifetime of this document. The implementation resolves the first connected input with the approved ID when publishing. Use unique IDs. The collector marks the owner and retained lists. The document has one active shared selection of up to four files, at most 320 KiB of payload, subject to the remaining 384 KiB arena. Changing selection consumes more arena space.

[Review](consent.png) · [Transfer](sharing.png) · [Submission and sharing](picked.log) · [Read without submission](readlist.log) · [Two retained lists](policycheck.log)

## Cross-origin access

[![Two TLS hosts exercise the browser's CORS policy](credentials.png)](credentials.png)

For XHR use an absolute HTTPS URL with a path. To opt in, assign `req.withCredentials=true` before sending. For a buffered Fetch GET use `fetch("https://www.atlas.test/read",{mode:"cors",credentials:"include"})`. This parser expects these options in the order shown. Omit the credentials option for the anonymous path.

- [Anonymous requests](cross.log) send no cookies to the other host. An exact allow-origin value or a wildcard is required.
- [Opted-in requests](credentials.log) require one exact allow-origin value and one allow-credentials value of lowercase `true` before response exposure. A wildcard, missing permission, repeated permission or different case fails. Only Secure, host-only, root-scope cookies explicitly marked SameSite=None are eligible on the foreign path. This deliberately narrow profile treats every other host as foreign.
- [Binary Blob POSTs and uploads with listeners](permit.log) negotiate permission first. OPTIONS carries no cookie. The tested 204 reply grants POST and, for Blob, the content-type header. With credentials both the preflight and final response must grant credentials. See the [wire check](grant.log).
- CORS controls response access. Sending a simple request can precede validation of its reply. Use disposable data. The test peer serves two DNS names on a private network. General method lists, arbitrary headers, cross-origin redirects, custom ports, preflight caching, site partitioning and full cookie semantics remain open.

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

The [response converter](response44ac.py) supports all six values on the tested HTTP 200 path. See the [guest page](typed44ac.py) and [trace](typed.log).

| responseType | Read through response |
|---|---|
| Empty string or text | Text, also available through responseText |
| json | Native value decoded by the existing JSON interpreter. Invalid syntax returns null. |
| arraybuffer | Mutable binary bytes accessible through Uint8Array |
| blob | Byte sequence with the received MIME type |
| document | Detached tree for recognized HTML or XML media types. Use node traversal and querySelector. |

The detached tree uses the existing HTML parser. It shares the document node quota and runs no scripts. General XML semantics, malformed-input recovery and full browser DOM conformance remain open. Text uses the existing limited character projection. Plain text containing a less-than sign, ampersand or NUL is refused.

### ArrayBuffer and typed bytes

[Native byte operations](binary44ac.py) include zero-initialized allocation, byteLength, signed slice bounds and Uint8Array views of an entire buffer. A view shares writes with other views of the same buffer. A slice is an independent copy. Use named bindings for binary Fetch and XHR bodies. The queue copies their bytes at send time. Blob and File accept buffers and views as parts. Use `blob.arrayBuffer().then(...)`, `await blob.arrayBuffer()` in a named async function or `reader.readAsArrayBuffer(file)`. See [offline comparisons](binarycheck.log). Partial views, DataView, transferable buffers and the full typed-array method family remain open.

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

The [larger test page](xhrtest44ac.py) sends 49,157 bytes. Compare [the completed upload](pending.png) with [the server reply](receipt.png). The separate [dispatch test](xcontrol44ac.py) exercises [GET, multipart POST, abort and error handling](dispatch.png).

### Supported script operations

- [File and Blob](blob44ac.py) accept up to 60 parts including strings, existing objects and inline Uint8Array literals. Use a named binding for the result. Read `size` and `type`, plus File `name` and `lastModified`. Supplied timestamps use 32-bit numbers and default to zero. MIME strings accept up to 127 printable ASCII bytes. Slices use byte offsets and support negative indices. Use `blob.text().then(...)` for UTF-8 text.
- [FileReader and XMLHttpRequest](xhr44ac.py) share 16 object records per document. FileReader queues `readAsText` and publishes `result` on completion. Scripts can use page-created bytes. The desktop picker grant remains with the native form path. The optional FileList snapshot requires the separate R or S confirmation described above. General charset conversion, streams and data URL readers remain open.
- Use asynchronous `open` with uppercase GET or POST and a root-relative same-host path or an absolute HTTPS URL for CORS. Use `send()` for GET. For POST use a string, named File, Blob or FormData. The [network pump](pump44ac.py) yields during transmission. `abort()` signals cancellation. The request exposes `readyState`, `status`, `responseText` and typed `response`.
- Assign a handler or use `addEventListener` with an inline block. The upload target supports progress and load. Progress includes `loaded`, `total` and `lengthComputable`. Counts include multipart framing where present and exclude HTTP headers. Updates can be batched. The request supports load, error, abort, loadend and terminal readystatechange. Each event has one handler slot. The supported path skips intermediate header and loading notifications.
- A supported 503 reaches load with status 503. Protocol, transport and policy errors reach the error path. Synchronous XHR and full browser event semantics remain open.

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

The [control renderer](controls44ac.py) assigns a separate action to a file input. The [native form handler](input44ac.py) accepts one named file control inside a POST form with the multipart encoding. Use a quoted root-relative action, or omit the action for the current page. Fields before and after the file are sent in document order. Use typed text and quoted hidden values of at most 47 bytes each. Keep field names within 40 printable ASCII bytes without quotes or backslashes. The form path rejects a second file control, a separate authority and unsupported methods. Successful-control rules and client validation are incomplete.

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

The [multipart encoder](formdata44ac.py) supports the empty constructor and append, set, delete, get, getAll and has. To mix binary data with text, use `data.append("trip",file)` or `data.set("trip",blob,"map.bin")`. Queueing a POST freezes field order, payload and boundary. The delete above affects subsequent reads. Let Fetch or XHR set the multipart header. Names containing controls or double quotes are refused during encoding. FormData from a DOM form and entry iterators remain open.

[![Two files and the HTTPS destination in the Zero OS address bar](selected.png)](selected.png)

## Send files without an HTML form

1. Grant network access and open a receiving HTTPS page. It must accept multipart POST at the current path, with one field named `file` per selection. Use disposable data.
2. Press **O** in the browser, **V** in Files, then select a dense file and press **A**. Repeat **O**, **V**, selection and **A** to add a file. The volume's **O** action still opens HTML.
3. Read the filenames and destination in the address bar. Press **Y** once to send the group or **Esc** to discard it. During transfer, **Esc** stops further delivery. The server may already have received bytes.
4. Keep this document open. The guest can process clicks and independent requests while the upload runs. The address bar reports completion for a supported HTTP 200 text or JSON reply. The response does not replace the page.

[![The page received a separate service response while the upload reply was held](working.png)](working.png)

The [resident picker](access44ac.py) holds four selection slots. Use **N** to review longer confirmations before accepting. Each name uses up to 19 ASCII letters, digits, periods, underscores or hyphens. The [browser](attach44ac.py) accepts nonempty files up to 1 GiB each, subject to volume capacity and a 32-bit aggregate length including framing. The [VM run](multi.log) covers two files of 65,539 and 12,345 bytes. The per-request timestamp separator has no payload collision scan. This shortcut targets the current page. Persistent background tasks and resumable transfer remain open.

See [completion](sent.png), [cancellation](cancel.log), [single file](diskpost.log), [1 MiB page upload](upload.png) and [recovered profile](recovered.png).

## Reassign script variables

The [script runtime](js44ac.py) supports replacing mutable strings, booleans and null values in its declaration subset. Reassigning a variable after queueing a request leaves earlier POST snapshots intact. See [the script comparisons](sitecheck.log) and [the simultaneous POST test](parallel.log).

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

The [request parser](site44ac.py) accepts a quoted relative or root-relative URL and ordered options. A body can also be a string or the result of JSON.stringify. For JSON, put `headers:{"Content-Type":"application/json"}` between method and body. Omit body for an empty POST. Forms send named text inputs as application/x-www-form-urlencoded. The [writer](upload44ac.py) sends a prefix together with the handshake, then continues headers and body across TLS records. It yields between groups of up to 16 records and retries when the device is busy.

## Persistent state

- Set a host-only cookie with `document.cookie="view=Blue; Path=/; Secure; Max-Age=3600"`. Without a lifetime it belongs to the current window. The [clock and expiry logic](calendar44ac.py) accepts integer Max-Age and a fixed GMT date such as `Wed, 21 Jan 2037 07:28:00 GMT`. Max-Age takes precedence, caps positive durations at 400 days and removes the row on a nonpositive duration. Expiry depends on the guest RTC. The working calendar covers 2000–2099.
- Server-set HttpOnly rows remain hidden from scripts and cannot be replaced by them. Path must be / or default to / on a top-level path. Domain and other paths are refused. Strict and Lax tokens are accepted within this same-host profile. It has no general cross-site cookie policy.
- Both [storage areas](storage44ac.py) provide length, key(index), getItem, setItem, removeItem and clear. Records share a byte quota per area. Removal compacts the area. A replacement that cannot fit leaves the previous value intact. Replacing a key can change enumeration order.
- The [supervisor](extent44ac.py) alternates between two 96 KiB banks and commits each accepted local change separately. A subsequent script failure cannot undo it. If both new banks are blank, the [importer](legacy44ac.py) reads the newest valid v20 profile, including persistent cookies. If that area is also blank it checks v19 localStorage. Old banks stay intact. The next persistent mutation writes the new format. Session storage and session cookies end with the window.
- Only use disposable data. One profile shares two plaintext, checksummed banks. An older valid bank may restore earlier values, including cookies. The browser checks their expiry at use. There is no profile encryption, authenticated disk state or profile rollback prevention.

## Resource limits

| Resource | v29 |
|---|---|
| Simultaneous HTTPS | 16 TCP rings under one revocable grant, 17 job slots shared with timers and callbacks |
| [Network memory](dual44ac.py) | 96 private RW/NX pages per index through the highest active index, 6 MiB at peak |
| Script FormData | Up to 60 ordered name/value pairs per object. Text and snapshots share the 384 KiB document arena. |
| String POST | Up to 15 immutable string spans, 8 KiB header workspace, 490 payload bytes per continuation record |
| Buffered Fetch body and response headers | 208 KiB and 32 KiB |
| Long strings and response values | 384 KiB shared per document. Reusing spans can send more bytes than the arena holds |
| Web Storage | 90,076 bytes per area including 72 bytes per row plus key and value bytes |
| Cookie jar | 15 rows across hosts, 60-byte name and 300-byte value |
| Origin | Normalized host up to 62 bytes, HTTPS on the service's fixed port |
| Active heap and signed executable mapping | 2,048 records and 312 KiB |

Admission remains bounded. A freed lower index is reusable immediately. Memory above the last active index returns to the supervisor. Named async function bodies are limited to 936 bytes. The inline Fetch shortcut assembles text spans. Use a named Blob for binary data. General binary streams, general Fetch options, HTTP/2, IndexedDB and full ECMAScript remain outside this profile.

Runtime instructions are hand-written x86-64 bytes. Python places byte sequences, resolves labels, signs packages and runs external tests. The release retains the managed public transport. Direct TLS fixtures use independent disposable signatures.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures. Run the commands sequentially with adequate temporary disk space. Set TMPDIR to a short disk-backed path when the default temporary filesystem is small.

```sh
(cd os44ac && sha256sum -c SHA256SUMS)
python3 -Bu os44ac/sign44ac.py
python3 -Bu os44ac/evidence44ac.py
python3 -Bu os44ac/cachecheck44ac.py
python3 -Bu os44ac/journey44ac.py reboot-run
python3 -Bu os44ac/google44ac.py google-run
python3 -Bu os44ac/reuse44ac.py reuse-run
python3 -Bu os44ac/change44ac.py change-run
python3 -Bu os44ac/routing44ac.py routing-run
python3 -Bu os44ac/fieldcheck44ac.py
python3 -Bu os44ac/status44ac.py status-run
python3 -Bu os44ac/outcome44ac.py outcome-run
python3 -Bu os44ac/rejected44ac.py rejected-run
python3 -Bu os44ac/policycheck44ac.py
python3 -Bu os44ac/readlist44ac.py read-run
python3 -Bu os44ac/credentials44ac.py credentials-run
python3 -Bu os44ac/grant44ac.py grant-run
python3 -Bu os44ac/listcheck44ac.py
python3 -Bu os44ac/responsecheck44ac.py
python3 -Bu os44ac/picked44ac.py picker-run
python3 -Bu os44ac/typed44ac.py types-run
python3 -Bu os44ac/cross44ac.py origins-run
python3 -Bu os44ac/permit44ac.py preflight-run
python3 -Bu os44ac/xhrtest44ac.py xhr-run
python3 -Bu os44ac/xcontrol44ac.py control-run
python3 -Bu os44ac/packet44ac.py
python3 -Bu os44ac/script44ac.py
python3 -Bu os44ac/actions44ac.py
python3 -Bu os44ac/visits44ac.py
python3 -Bu os44ac/audit44ac.py
python3 -Bu os44ac/wire44ac.py
python3 -Bu os44ac/scale44ac.py scale-run
python3 -Bu os44ac/scale44ac.py queue-run --queue
python3 -Bu os44ac/forms44ac.py form-run
python3 -Bu os44ac/multi44ac.py multi-run
python3 -Bu os44ac/multi44ac.py group-run --form
python3 -Bu os44ac/cancel44ac.py cancel-run
python3 -Bu os44ac/diskpost44ac.py disk-upload-run
python3 -Bu os44ac/upgrade44ac.py
python3 -Bu os44ac/transfer44ac.py upload-run
python3 -Bu os44ac/parallel44ac.py
python3 -Bu os44ac/migration44ac.py
python3 -Bu os44ac/profile44ac.py profile-run
python3 -Bu os44ac/live44ac.py live-run
python3 -Bu os44ac/requests44ac.py
python3 -Bu os44ac/pair44ac.py pair-run
python3 -Bu os44ac/recovery44ac.py
python3 -Bu os44ac/interactive44ac.py interactive-run
python3 -Bu os44ac/guard44ac.py
python3 -Bu os44ac/ceiling44ac.py
python3 -Bu os44ac/integrity44ac.py
python3 -Bu os44ac/readback44ac.py
python3 -Bu os44ac/direct44ac.py direct-run
python3 -Bu os44ac/large44ac.py large-run
for mode in book disk images bad
do
  python3 -Bu os44ac/regression44ac.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44ac/check44ac.py r12.der r13.der
python3 -Bu os44ac/verify44ac.py public-run
python3 -Bu os44ac/open44ac.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Run `python3 -Bu os44ac/reference44ac.py` with Chromium and Playwright available. It uses the [guest fixtures](reuse44ac.py) over two loopback HTTP origins. The [comparison](reference.log) records visible results, request counts and the difference in handling foreign destinations.


With Chromium and Playwright available, run `python3 -Bu os44ac/outcomecheck44ac.py` from the repository root. It serves the two guest pages over loopback HTTP, with local origin names in place of the HTTPS lab names. The [comparison](outcomecheck.log) records 13 matching values. The malformed 6x1 status line is reported separately. Chromium exposed code 6 and the page kept its initial message. Zero Browser raised a protocol error and displayed 0.


Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44ac.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44ac.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44ac/binarycheck44ac.py
python3 -Bu os44ac/apicheck44ac.py
python3 -Bu os44ac/formcheck44ac.py
python3 -Bu os44ac/sitecheck44ac.py
python3 -Bu os44ac/interop44ac.py
python3 -Bu os44ac/jobcheck44ac.py
python3 -Bu os44ac/valuecheck44ac.py
python3 -Bu os44ac/eventcheck44ac.py
python3 -Bu os44ac/stylecheck44ac.py
python3 -Bu os44ac/oracle44ac.py --matrix --strict
python3 -Bu os44ac/compare44ac.py --matrix --strict
```
