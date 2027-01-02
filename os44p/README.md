# Zero Browser v16 · R44-P

[Engineering results](../research/R44-P.md) · [Signed package](browser.pzapp) · [Checksums](SHA256SUMS) · [Prior release](../os44o/README.md)

[![QEMU guest after two clicks in the travel planner](budget.png)](budget.png)

## Runtime

Zero OS runs directly authored x86-64 bytes for the [browser](application44p.py), [layout cascade](cascade44p.py), [DOM queries](selectors44p.py), [event dispatch](propagation44p.py) and [interpreter](js44p.py). External tools place the bytes, resolve labels, create signed test media and verify the results. The application uses the signed v16 resident profile and PZXP0001 manifest together. No guest Python, compiler, assembler or host DOM is involved.

| Property | R44-O | R44-P |
|---|---:|---:|
| Signed package in bytes | 117,320 | 119,126 |
| Release RX pages | 30 | 31 |
| Metadata pages including rollback | 54 | 58 |
| Managed records | 2,048 | 2,048 |
| Live and rollback record pages on demand | 0–512 | 0–512 |
| Maximum RX mapping | 312 KiB | 312 KiB |
| Maximum packed extension | 252 KiB | 252 KiB |

## Supported behavior

- The CSS layout pass handles type, universal, ID and class selectors in compounds, descendant and child chains, and comma groups. It ranks up to four terms per chain with explicit precedence for inline declarations and importance. The 128 rule slots are shared by all terms. The inherited layout scanner still uses folded identifier hashes.
- DOM query selectors have a separate 16-term budget per query. They also support adjacent and general siblings, `:scope` on elements, `:first-child`, `:last-child`, `:only-child` and `:empty`. Traversal preserves document order and emits one hit per node across overlapping groups. A query has a budget of 1,048,576 matching attempts.
- `children`, `childNodes`, `getElementsByTagName` and single-token `getElementsByClassName` retain the root and follow current links when read. Use a binding for a document result. Length, indexing and `item` work on the view. An absent item returns null. Invalid live bracket indices are refused. `querySelectorAll` keeps a static list with traced references.
- Click and input listeners can register on the document or an element. Boolean capture, target and bubble dispatch use a frozen path. Handlers can read `event.eventPhase` in arithmetic and use target and current element IDs in text. Both propagation stop methods are implemented. A failed handler rolls back the event's browser state. The collector waits until dispatch ends.
- Remaining limits include eight combined function and listener slots, 32 document bindings, a 4 KiB string store, 356-byte inline payloads and 60-item ordinary arrays. Attribute and functional pseudo-class selectors, arbitrary event types, listener removal, the full JavaScript language and general web-platform compatibility remain open.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures.

```sh
(cd os44p && sha256sum -c SHA256SUMS)
python3 -Bu os44p/sign44p.py
python3 -Bu os44p/evidence44p.py
python3 -Bu os44p/packet44p.py
python3 -Bu os44p/script44p.py
python3 -Bu os44p/actions44p.py
python3 -Bu os44p/visits44p.py
python3 -Bu os44p/audit44p.py
python3 -Bu os44p/interactive44p.py interactive-run
python3 -Bu os44p/guard44p.py
python3 -Bu os44p/ceiling44p.py
python3 -Bu os44p/integrity44p.py
python3 -Bu os44p/readback44p.py
python3 -Bu os44p/direct44p.py direct-run
python3 -Bu os44p/large44p.py large-run
for mode in book disk images bad
do
  python3 -Bu os44p/regression44p.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44p/check44p.py r12.der r13.der
python3 -Bu os44p/verify44p.py public-run
python3 -Bu os44p/open44p.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44p.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44p.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44p/interop44p.py
python3 -Bu os44p/eventcheck44p.py
python3 -Bu os44p/stylecheck44p.py
python3 -Bu os44p/oracle44p.py --matrix --strict
python3 -Bu os44p/compare44p.py --matrix --strict
```
