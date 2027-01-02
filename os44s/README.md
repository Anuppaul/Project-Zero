# Zero Browser v19 · R44-S

[VM report](../research/R44-S.md) · [Signed browser](browser.pzapp) · [SHA-256 manifest](SHA256SUMS) · [v18](../os44r/README.md)

[![Zero OS displaying the response to a JSON booking request](booking.png)](booking.png)

The [test page](profile44s.py) uses a fictional ferry service at a private HTTPS origin. It saves a destination, sends a booking request and displays the server response. The visible cookie is synthetic. The second cookie reaches the server but stays hidden from the page.

## Page example

This example expects a server that accepts a small JSON body and returns a nonempty HTTP 200 text/plain response. The user must grant network access in Zero OS.

```html
<body>
  <p id="result">Sending</p>
  <script>
    localStorage.setItem("stop","Belur");
    sessionStorage.setItem("line","Express");
    document.cookie="view=Blue; Path=/; Secure";
    let data={fare:24};
    fetch("/book",{
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify(data)
    }).then(r=>r.text()).then(t=>{
      document.getElementById("result").textContent=t;
    });
  </script>
</body>
```

## Supported behavior

- **Scheduling.** The [queue](jobs44s.py) admits up to 15 jobs and the [transport](pump44s.py) services up to eight simultaneous HTTPS connections. Resuming a transfer is allowed when new connections must wait. The OS [routes packets](dual44s.py) under a single revocable grant. TCP state uses eight reserved rings. The supervisor leases private RW/NX pages for TLS and response data up to the highest occupied index. Completing a lower index leaves a reusable gap until the upper connections drain.
- **POST.** Use a quoted relative or root-relative URL. Fetch accepts the ordered options shown above. Omit headers for UTF-8 text and omit body for an empty POST. The only explicit header supported here is the JSON content type shown. The browser copies the body at submission. A same-origin HTML form with method POST sends named text inputs as application/x-www-form-urlencoded. Navigation does not retain a replayable body. GET remains the default.
- **Cookies.** The guest accepts a limited host-only session cookie profile. Use Path=/, or omit Path on a top-level path. Secure and server-set HttpOnly are supported. A script cannot overwrite or delete an HttpOnly row. Max-Age=0 removes a matching row. Domain, other paths, positive lifetimes, Expires and unrecognized attributes are refused. Strict and Lax tokens are accepted in this same-host profile. General cross-site policy, public suffix handling and persistent cookies remain open.
- **Web Storage.** localStorage and sessionStorage expose length, getItem, setItem, removeItem and clear. Missing keys return null. The origin comparison uses the complete normalized hostname because this profile only fetches HTTPS at the service's fixed port. Session state and cookies belong to the running browser window. Local records survive a reboot. Each accepted local mutation commits separately. A later script error does not undo a completed disk write. The guest currently has a single browser profile with no separate user logins.
- **JavaScript.** String converts supported primitive values. String variables accept includes, startsWith, endsWith, toUpperCase and toLowerCase. Comparisons operate on UTF-8 bytes with no optional position argument. Case mapping changes ASCII letters only. The [v18 JSON, async and streaming profile](../os44r/README.md) still applies.

## Bounds

| Resource | v19 limit |
|---|---|
| Active HTTPS transfers | 8, with 16 subresource attempts per document |
| Per-index memory lease | 96 pages, 128 KiB TLS state and 256 KiB receive window |
| POST body and entire HTTP request | 124 bytes and 416 bytes including headers and cookies |
| Buffered API body and header | 192 KiB and 32 KiB |
| Long string and response arena | 384 KiB per document |
| Rows per storage area | 15 shared across hosts in each of three separate areas |
| Key or cookie name and value | 60 and 300 bytes |
| Active heap and signed executable mapping | 2,048 records and 312 KiB |

The request writer rejects oversize combinations without truncating them. The cookie and storage quotas can be exhausted by a single host. This version has no general uploads, arbitrary request options, cross-origin Fetch, HTTP/2 multiplexing, full ECMAScript environment, IndexedDB or storage events. Use disposable data in the VM. Local records are plaintext. Their checksums detect corruption and cannot authenticate a disk against tampering.

## Layout

The executable instructions in [site44s.py](site44s.py), [events44s.py](events44s.py), [js44s.py](js44s.py) and [extent44s.py](extent44s.py) are hand-written x86-64 byte sequences. Labels and displacement records place the instructions in the signed image. Python handles external placement, packaging, reference servers and observation. Zero OS executes the browser and supervisor directly. The private TLS fixtures use separate lab signatures. The release package keeps the existing managed public transport and trust policy.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures. Run the commands sequentially with adequate temporary disk space. Set TMPDIR to a short disk-backed path when the default temporary filesystem is small.

```sh
(cd os44s && sha256sum -c SHA256SUMS)
python3 -Bu os44s/sign44s.py
python3 -Bu os44s/evidence44s.py
python3 -Bu os44s/packet44s.py
python3 -Bu os44s/script44s.py
python3 -Bu os44s/actions44s.py
python3 -Bu os44s/visits44s.py
python3 -Bu os44s/audit44s.py
python3 -Bu os44s/wire44s.py
python3 -Bu os44s/scale44s.py scale-run
python3 -Bu os44s/scale44s.py queue-run --queue
python3 -Bu os44s/profile44s.py profile-run
python3 -Bu os44s/live44s.py live-run
python3 -Bu os44s/requests44s.py
python3 -Bu os44s/pair44s.py pair-run
python3 -Bu os44s/recovery44s.py
python3 -Bu os44s/interactive44s.py interactive-run
python3 -Bu os44s/guard44s.py
python3 -Bu os44s/ceiling44s.py
python3 -Bu os44s/integrity44s.py
python3 -Bu os44s/readback44s.py
python3 -Bu os44s/direct44s.py direct-run
python3 -Bu os44s/large44s.py large-run
for mode in book disk images bad
do
  python3 -Bu os44s/regression44s.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44s/check44s.py r12.der r13.der
python3 -Bu os44s/verify44s.py public-run
python3 -Bu os44s/open44s.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44s.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44s.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44s/sitecheck44s.py
python3 -Bu os44s/interop44s.py
python3 -Bu os44s/jobcheck44s.py
python3 -Bu os44s/valuecheck44s.py
python3 -Bu os44s/eventcheck44s.py
python3 -Bu os44s/stylecheck44s.py
python3 -Bu os44s/oracle44s.py --matrix --strict
python3 -Bu os44s/compare44s.py --matrix --strict
```
