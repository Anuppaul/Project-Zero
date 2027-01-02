# Zero Browser v13 · R44-M

The browser now keeps a linked document tree across script calls and user events. The loader gives the interpreter its own executable frames and places mutable records in a separate private mapping. Use the [matching OS profile](lab44m.py) and [signed package](browser.pzapp) together.

[![Delta Atlas after the second click in the guest](budget.png)](budget.png)

[First view](planner.png) · [First click](added.png) · [Editing](typed.png) · [Preview](preview.png) · [Search results from the test form](results.png) · [Measurements and limitations](../research/R44-M.md)

## A live node example

For a page with `<div id="route"><p>Old</p></div>`, this example moves the original paragraph under a new section and changes its text through the original handle.

```js
const route=document.getElementById('route');
const stop=route.firstChild;
const section=document.createElement('section');
route.insertBefore(section,stop);
section.appendChild(stop);
stop.textContent='River ferry';
```

[Tree operations](tree44m.py) index the composed markup on demand. The parser resumes at the last projected byte when more input arrives. Element and text records retain their identity during a move. Parent, first and last child, previous and next sibling, childNodes and children indexing and length, and nodeType are available through handles. Operations include appendChild, insertBefore, replaceChild, removeChild, remove, append, prepend and replaceChildren for supported arguments. A cycle or a mismatched reference child fails before the move. The renderer walks reachable nodes iteratively and feeds the existing layout engine. Simple direct edits can still use the compact markup path before a tree is requested.

This is a bounded DOM implementation. The parser expects the supported lower-case markup, handles quoted attributes and common void tags, and does not implement HTML5 error recovery, arbitrary selectors, namespaces, shadow trees, full event propagation or every DOM interface. Creation is limited to the element names in [the interpreter](js44m.py). Text and opening-tag spans fit 356 bytes per record, longer input text may occupy several records, and IDs and classes use short simple names. A node list supports indexing and length on access. It is not a first-class JavaScript collection. The browser still has a restricted JavaScript language and a 2,048-statement budget.

## Memory and release format

- The [loader](extent44m.py) verifies the normal 74,240-byte signed head. Its manifest commits to the byte count and SHA-256 of a separately stored packed extension. The first 16 code pages stay in the head. The decoded tail uses 1 to 25 extra pages. The release uses 19 code pages. The profile allows 164 KiB of executable mapping and 104 KiB of packed extension data.
- Installation reads the extension from the lab distribution at LBA 8192. The work disk reserves two ranges starting at LBAs 14336 and 14592. The resident writes, flushes and verifies the inactive bank before catalog publication and rechecks the selected bank at admission. The package uses one browser identity and the lab provisions one extension per distribution. Older profile loaders cannot load this format.
- The [allocator](heap44m.py) reuses free 512-byte cells for objects, arrays and nodes. It shares 256 cells among them. The 78 RW/NX pages include links, collector workspace and an event undo copy. The mapping is reserved at launch. Allocation within it is dynamic. The string store has 4 KiB of live capacity.
- At an outer statement boundary, 32 allocations or 3 KiB of string usage trigger tracing. Globals, current callback locals and the document own the roots. The collector follows typed values and tree edges, sweeps unreachable cycles and compacts strings with forwarding offsets. No collection interrupts a partial expression or an active function. A single operation can exhaust the available space before the next safe point.
- [Event transactions](events44m.py) restore the saved heap, bindings, string data and allocation state on an interpreter error. Closing the browser revokes the extra frame leases and clears all 78 data pages.

The x86-64 runtime is authored as instruction bytes with label fixups. Python places the bytes, packages and signs lab builds, supplies test media and drives independent checks. The browser runs in the guest. No compiler, assembler, host DOM engine or JavaScript runtime builds or executes its application logic.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures.

```sh
(cd os44m && sha256sum -c SHA256SUMS)
python3 -Bu os44m/sign44m.py
python3 -Bu os44m/evidence44m.py
python3 -Bu os44m/packet44m.py
python3 -Bu os44m/script44m.py
python3 -Bu os44m/actions44m.py
python3 -Bu os44m/visits44m.py
python3 -Bu os44m/audit44m.py
python3 -Bu os44m/interactive44m.py interactive-run
python3 -Bu os44m/guard44m.py
python3 -Bu os44m/ceiling44m.py
python3 -Bu os44m/integrity44m.py
python3 -Bu os44m/readback44m.py
python3 -Bu os44m/direct44m.py direct-run
python3 -Bu os44m/large44m.py large-run
for mode in book disk images bad
do
  python3 -Bu os44m/regression44m.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44m/check44m.py r12.der r13.der
python3 -Bu os44m/verify44m.py public-run
python3 -Bu os44m/open44m.py --capture manual info.cern.ch httpbin.org/html
```

