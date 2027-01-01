# Zero Browser v5 · R44-E

[![Search results returned to Zero Browser over the VM network](search.png)](search.png)

[Two-word query](phrase.png) · [Following a result](story.png) · [Compact layout](narrow.png) · [JPEG and WebP](gallery.png) · [Evidence](../research/R44-E.md)

## What you can try

With Zero Browser focused, open the launcher with **F1**, toggle the selected app's network grant with **F2**, then press **Esc**. Press **L** or click the address bar. Type a location or phrase and press **Enter**. Use only non-sensitive lab data. HTTP traffic here is unencrypted.

| Input | Guest action |
|---|---|
| `sky` | Requests `/search?q=sky`. The test origin searches its three-item catalog. |
| `blue sky` | Requests `/search?q=blue%20sky`. The response contains one matching entry. |
| `http://peer.test/atlas` or `peer.test/atlas` | Requests the given path from the configured origin. |
| Click **Night sky** on the results page | Follows the returned link to `/story/01`. Left returns to results by fetching again. |
| **R** or **F** | R fetches again. F changes viewport and reflows locally. |
| `river`, `bangla` or `guide` | Resolves the signed library entry locally. **O** opens the separate file picker. |

The test uses one DNS name and a provisioned VM endpoint. It does not contact a public search engine. The search index is in the external origin fixture. The guest constructs the HTTP request, handles the response and renders it. A new response token is visible after reload. The inherited editor handles up to 38 typed characters. The semicolon key types a colon. Use lowercase ASCII.

## Run from the repository root

Use the [R44-C lab dependencies](../os44c/README.md#run-a-guest-session), [Q35 storage setup](../os43h/README.md) and [font assets](../os36/README.md). Keep assertions enabled and choose fresh output paths. These runs create disposable test media.

```sh
(cd os44e && sha256sum -c SHA256SUMS)
python3 -Bu os44e/sign44e.py
python3 -Bu os44e/audit44e.py
python3 -Bu os44e/coverage44e.py
python3 -Bu os44e/evidence44e.py
python3 -Bu os44e/open44e.py --capture operator 'night sky' peer.test/atlas
python3 -Bu os44e/verify44e.py network
python3 -Bu os44e/gallery44e.py gallery
for t in book disk images bad; do
    python3 -Bu os44e/regression44e.py "$t" --capture "$t" || exit 1
done
```

The operator runner sends keys to the guest using QMP. The guest runs a signed x86-64 payload. The Python files place byte records, patch displacements, issue lab media and run external tests. No compiler, assembler, host browser, CSS library or host codec runs inside the guest. Pillow supplies encoded test inputs and independent reference decodes. The released package uses lab signatures. The operator test grants access for the disposable browser session.

## Implementation scope

- [Resident network service](native44e.py) extends the R39 capability check with a browser-specific operation. ARP and DNS precede the TCP handshake. The stream uses sequence and acknowledgement checks, IPv4 and TCP checksums, a bounded receive buffer and the inherited timeout and retry path. Guest applications have no direct NIC access.
- [Address bar](application44e.py) formats GET requests and accepts successful length-framed responses. It checks for a single Content-Length, refuses transfer or content coding and exposes up to 16 root-relative links of up to 28 bytes. One previous search or address is saved for result navigation. Web state is temporary and is discarded when switching to a library document or another tab.
- [Layout](document44e.py) measures child counts, bases and growth weights in source order, then emits paint commands. It keeps the [R44-D subset](../os44d/README.md#document-profile) and adds fixed and fractional columns, single-track repeat, row and column gaps, flex rows, reversed rows, columns, basis, growth, proportional shrink, uniform-basis wrap, six main-axis distributions, row alignment, background stretch, min-height and max-width. A grid accepts up to eight positive integer px or fr tracks. The document has room for 2,048 elements, 128 selector entries and 512 display commands.
- [Image decoding](media44e.py) accepts embedded JPEG, JPG, WebP, PNG and BMP data URLs within the shared 163,840-pixel atlas. The JPEG path handles baseline Huffman-coded grayscale and interleaved YCbCr with 4:4:4, 4:2:2 or 4:2:0 sampling. [Lossless WebP](lossless44e.py) includes prefix codes, back-references, color cache, prediction, cross-color, subtract-green, palette unpacking and up to 80 prefix groups.

## Open work

**This is a bounded browser experiment.** The VM maps the logical origin to the assigned lab port. Only an in-order, close-terminated HTTP stream up to 8,192 bytes including headers is accepted. General DNS routing, arbitrary public URLs, public web search, HTTPS and certificate validation, redirects, chunked or compressed HTTP bodies, long streaming responses, asynchronous navigation, remote subresources and general browser history remain open.

CSS conformance remains open, including complex selectors, inline formatting, media queries, intrinsic sizing, reordering, mixed-basis wrapping, full cross-axis layout, explicit grid placement, spanning and minmax sizing. There is no script engine in this version. JPEG progressive scans, restart intervals, CMYK, lossy VP8, extended or animated WebP and some transform combinations remain unsupported. Do not use this profile to browse untrusted sites.
