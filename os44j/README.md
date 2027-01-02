# Zero Browser v10 · R44-J

[![CERN's World Wide Web project page in the guest](project.png)](project.png)

[CERN home](cern.png) · [End of the project page](project_end.png) · [Public article](novel.png) · [Input event](typed.png) · [Research and results](../research/R44-J.md)

## What you can try

With the network grant enabled, open `info.cern.ch` and click **Browse the first website**. The browser requests the destination over HTTPS. Press End, then use the toolbar arrows or Left and Right. Returning to the second page restores its scroll position when the reloaded layout still accommodates it.

[![A registered listener reacts to typed input on the private test site](typed.png)](typed.png)

The [interactive runner](interactive44j.py) supplies a temporary direct HTTPS origin. The guest receives the script as a separate file. A loop initializes the trip length. A DOMContentLoaded listener calculates the initial budget. **Add a day** calls a named function and a second listener in registration order. The length label changes after four days. Typing updates the note through an input listener. **Preview** runs the older inline handler. **Search** sends an encoded GET to the test server.

[Initial layout](planner.png) · [First click](added.png) · [Second click](budget.png) · [Preview](preview.png) · [GET response](results.png)

## Implementation

- [JavaScript](js44j.py) interprets integer expressions, signed remainder, comparisons, conditional blocks, bounded while loops and named no-argument procedures. It uses the existing text assignment and arithmetic operations. The interpreter shares a statement budget across calls and loop iterations.
- [DOM events](events44j.py) look up a button or text field by its action record and quoted ID. The browser copies callback bodies to private non-executable memory before the script response is recycled. It recognizes named, anonymous and arrow callbacks. Registered click and input handlers run on an editable copy. A failed evaluation discards pending text mutations and restores the numeric bindings. The input edit remains a separate action.
- [History](history44j.py) keeps 16 online visits. A successful layout commits the visit. A fresh navigation discards the forward branch. Reload replaces no entries. Back and Forward request the stored target again, including GET query strings, and restore the saved row when in range. There is no persistent browsing database, document cache, form snapshot or separate online history for each tab. Leaving the online session clears the active history.
- [HTML layout](controls44j.py) accepts selected unquoted metadata, legacy NEXTID, some omitted paragraph and definition-list endings and a stray anchor close. It maps selected typographic punctuation to available glyphs. Only exact same-host HTTP references qualify for an upgrade to HTTPS. No cleartext HTTP request is emitted.
- [Byte placement](edges44j.py) selects between explicitly specified short and near branch encodings at recorded relocation sites. It recomputes offsets until stable and verifies the destination of every relocation. The application retains the existing 64 KiB executable segment and RW/NX data. There is no guest compiler, assembler, JIT, Python engine, WebKit or Chromium.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures.

```sh
(cd os44j && sha256sum -c SHA256SUMS)
python3 -Bu os44j/sign44j.py
python3 -Bu os44j/evidence44j.py
python3 -Bu os44j/script44j.py
python3 -Bu os44j/actions44j.py
python3 -Bu os44j/visits44j.py
python3 -Bu os44j/audit44j.py
python3 -Bu os44j/interactive44j.py interactive-run
python3 -Bu os44j/guard44j.py
python3 -Bu os44j/direct44j.py direct-run
python3 -Bu os44j/large44j.py large-run
for mode in book disk images bad
do
  python3 -Bu os44j/regression44j.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44j/check44j.py r12.der r13.der
python3 -Bu os44j/verify44j.py public-run
python3 -Bu os44j/open44j.py --capture manual info.cern.ch httpbin.org/html
```

## Scope

This is an experimental browser for public test data. Do not enter credentials or personal details. Query strings are visible to the server and may be sent again when revisiting a page.

- Eight combined function and listener records, up to 936 source bytes each. At most 128 statements, eight nested call or block frames, 12 expression levels, 32 integer bindings and 1,023 bytes per text write. Use quoted IDs, braces and semicolon-separated statements. The supported input event spelling is `event.target.value`.
- No general JavaScript objects, arrays, closures, promises, timers, modules, full lexical scoping, event propagation or general DOM tree mutation. Unsupported code can stop a page from loading. Modern framework applications remain outside acceptance.
- [Prior limits](../os44i/README.md) still include 48 actions, 47 bytes per ASCII input, 63 bytes per resolved ordinary link, GET only, a 768 KiB handler input, 1 MiB static source, 1,024 paint records, 512 per viewport and 640 KiB of decoded pixels. The address display can clip long strings. Inline links can occupy separate lines. Layout is not pixel equivalent to a mainstream browser.
- The public run tests managed HTTPS. The direct HTTPS tests use isolated issuers and separate packages. Independent public trust, KVM, hardware and endurance remain open.
