# Zero Browser v8 · R44-H

[![Managed HTTPS rendering of the CERN home page](cern.png)](cern.png)

[Direct TLS test site](atlas.png) · [Compact](compact.png) · [Last page](end.png) · [1 MiB document](stream.png) · [Verification record](../research/R44-H.md)

## Run the signed browser

Use the repository's QEMU, OVMF and swtpm 2.0 lab. Run from the repository root with assertions enabled. The browser is a signed guest application. The host tools place bytes, issue disposable test packages, serve fixtures, drive QMP and read results. There is no compiler, assembler or host browser in the rendering path.

```sh
(cd os44h && sha256sum -c SHA256SUMS)
python3 -Bu os44h/sign44h.py
python3 -Bu os44h/evidence44h.py
python3 -Bu os44h/script44h.py
python3 -Bu os44h/audit44h.py
python3 -Bu os44h/direct44h.py direct-run
python3 -Bu os44h/large44h.py large-run
for mode in book images bad disk
do
  python3 -Bu os44h/regression44h.py "$mode" --capture "regression-$mode"
done
```

Use fresh capture directories. For the managed network test, the existing [lab proxy and trust store](../os44f/trust44f.py) must be available. Public markup, availability and search results can change. The additional transport checks take the two original public issuer certificates in DER format matching the [pinned policy](../os44g/anchors.json).

```sh
python3 -Bu os44h/verify44h.py public-run
python3 -Bu os44h/open44h.py --capture manual info.cern.ch saturn
python3 -Bu os44h/check44h.py r12.der r13.der
```

In a running guest, press **F1**, **F2**, **Esc** to allow network access. Press **L**, enter a location or search and press **Enter**. The existing address field accepts 38 lower-case ASCII characters. The semicolon key enters a colon. Use the arrow keys, **Page Up**, **Page Down**, **Home** and **End** to scroll, and **F** to reflow. Search and its destination prompt retain their own UI.

## Browser behavior

- [Navigation](web44h.py) sends a separate TLS 1.3 GET for each supported same-origin dependency. The [HTTP layer](reader44h.py) checks the expected MIME family before delivery. Normal web navigation has no article extractor. Unsupported markup, failed resources and oversized documents can fail navigation.
- [Resource processing](resources44h.py) handles quoted attributes on lower-case stylesheet links, images and classic scripts. Paths may be relative to the document directory or rooted at the origin. Absolute URLs, scheme-relative URLs and fragments in resource paths are refused. Stylesheet rules enter the existing cascade in source order. Images enter the native decoder via an in-memory data URI. The guest interprets scripts while building the document, before layout.
- [JavaScript](js44h.py) covers initialized integer variables, assignment, checked integer arithmetic, exact division, parentheses, single-line comments and plain text writes to earlier leaf elements. Use document.getElementById or document.querySelector with a literal ID and assign textContent. String-first concatenation can include integer results. A document shares up to 32 numeric bindings, 128 statements and 12 nested expression levels. A text write allows up to 1,023 bytes. No eval, executable page memory or general host API is exposed.
- [Scrolling](scroll44h.py) keeps a private list of up to 1,024 commands, then selects intersecting commands for long pages. The existing read-only compositor snapshot accepts up to 512 commands per viewport. The long-page keyboard path pages through the document. Full keyboard traversal of links beyond the old row index remains open.
- The earlier [trust and codec boundaries](../os44g/README.md) still apply. This is experimental software for public test data. Avoid passwords and private accounts.

## Limits

The source limit is 1 MiB for static layout. The resource processing path takes at most 851,904 bytes of initial HTML, up to 16 sequential subrequests and 720,832 bytes per subresponse including headers. Expanded markup must fit in 1 MiB including inline styles and base64. A larger static document bypasses resource expansion and default styling. The decoder's base64 input ceiling is now 873,472 bytes to reserve the private command list. The shared decoded pixel budget remains 640 KiB.

The engine supports a strict HTML and CSS subset, baseline JPEG, lossless WebP and selected PNG and BMP encodings. It does not implement the full HTML error recovery algorithm, general URL resolution, unrestricted hyperlink navigation, cross-origin loading, CSS imports, async scripts, modules, a live DOM, events, general ECMAScript or framework applications. Managed public access and a private direct endpoint were tested separately. Public-origin authentication independent of the proxy remains unqualified.
