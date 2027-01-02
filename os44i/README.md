# Zero Browser v9 · R44-I

[![The guest previews a typed destination after two button presses](preview.png)](preview.png)

[Initial page](planner.png) · [First increment](added.png) · [Text entry](typed.png) · [GET result](results.png) · [CERN](cern.png) · [Test report](../research/R44-I.md)

## Try the interactive page

Run `python3 -Bu os44i/interactive44i.py interactive-run` in the Project Zero VM lab. The runner boots the guest, installs the app, supplies keyboard and mouse events and checks the server's requests. It creates a fresh local HTTPS site with its own test issuer. The five screenshots above come from this fixture. The deployed package has separate trust material.

1. The browser opens the planner and fetches its CSS and script. Pressing **Add a day** twice changes the count from two to four.
2. Click the destination field. Type a destination, use Backspace for corrections or Esc to leave the field. **Preview** copies the current field value to the page without another request.
3. **Search** or Enter in a field sends a GET. The test checks the encoded query, the address shown by the guest and the response text.
4. **Field notes** and **About** open same-origin destinations. Left returns to the originally typed location. This is one return target, without a multi-entry history stack.

## Code boundaries

- [Control layout](controls44i.py) assigns a private record to each supported link, form, input or button. The display list carries numeric identifiers. The browser keeps document pointers and field values on its own non-executable pages. The top 64 KiB of decoder scratch is reserved for live state. PNG expansion stays below that region.
- [Event dispatch](events44i.py) validates the selected record, routes focused keys, serializes named fields in document order and returns to the existing HTTPS client. Ordinary web links, local book links and search results have separate paths. A new navigation clears input state.
- [The interpreter](js44i.py) supports integer bindings, simple arithmetic, postfix increment and decrement statements, compound addition, subtraction and multiplication, string concatenation and selected ID-based text writes. An inline button handler can read a text field through `document.getElementById('id').value`. It runs against a scratch copy with a backup of numeric bindings. An interpreter error restores the bindings and discards the edits. A successful handler runs layout again. This rollback covers evaluation errors, without promising rollback of a subsequent layout failure.
- [Package layout](application44i.py) adds cooperative scheduler calls within lengthy HTTPS verification loops. It preserves the resident watchdog policy. The guest executes directly authored x86-64 bytes. Python handles external placement, signing, test origins, QMP input and verification. No guest JIT, compiler, assembler or host renderer is needed.

## Reproduce

Run from the repository root on x86-64 with assertions enabled. Use the project's QEMU, OVMF, swtpm 2.0, Python cryptography and Pillow setup. Use a new directory for each capture. The first three commands check stored evidence. The later commands run new tests.

```sh
(cd os44i && sha256sum -c SHA256SUMS)
python3 -Bu os44i/sign44i.py
python3 -Bu os44i/evidence44i.py
python3 -Bu os44i/actions44i.py
python3 -Bu os44i/script44i.py
python3 -Bu os44i/audit44i.py
python3 -Bu os44i/interactive44i.py interactive-run
python3 -Bu os44i/guard44i.py
python3 -Bu os44i/direct44i.py direct-run
python3 -Bu os44i/large44i.py large-run
for mode in book disk images bad
do
  python3 -Bu os44i/regression44i.py "$mode" --capture "regression-$mode"
done
```

The live tests require the [managed proxy and trust configuration](../os44f/trust44f.py). The certificate check takes two DER issuer files matching the [pinned policy](../os44g/anchors.json). Public content and issuer validity change over time.

```sh
python3 -Bu os44i/check44i.py r12.der r13.der
python3 -Bu os44i/verify44i.py public-run
python3 -Bu os44i/open44i.py --capture manual info.cern.ch saturn
```

## Compatibility

This is an experimental profile for public test data. Keep credentials and personal information out of it. GET values are visible in URLs and server logs.

- At most 48 action records in total. Each single-line field accepts up to 47 bytes from the current ASCII key map. Bengali text rendering and script strings do not imply Bengali form entry. Use quoted attributes and named text inputs with ASCII letters, digits or underscores in the name.
- Use an explicit action without a query and an omitted or GET method. Link targets support root-relative, current-directory and exact same-origin HTTPS paths within a 63-byte resolved URL. General URL normalization, fragments, cross-origin links, POST, password controls, file upload and cookies remain outside the profile.
- Interactive handlers accept up to 768 KiB of composed markup. Script limits include 32 numeric bindings, 128 statements, 12 expression levels and 1,023 bytes per text write. The supported operations do not implement general DOM event propagation, arbitrary JavaScript, timers, modules or framework applications.
- The [R44-H layout and resource limits](../os44h/README.md) remain in force, including a 1 MiB static source, up to 16 sequential resource requests, 1,024 paint records, 512 per viewport and a 640 KiB pixel atlas. Public Internet qualification independent of the managed proxy, KVM and physical testing remain open.
