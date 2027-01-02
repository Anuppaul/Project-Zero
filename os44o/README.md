# Zero Browser v15 · R44-O

[Engineering results](../research/R44-O.md) · [Signed package](browser.pzapp) · [Checksums](SHA256SUMS) · [Prior release](../os44n/README.md)

[![QEMU framebuffer of the route planner](budget.png)](budget.png)

## Implementation

The [loader](extent44o.py), [managed heap](heap44o.py), [DOM](tree44o.py), [selector engine](selectors44o.py) and [JavaScript interpreter](js44o.py) run as explicitly authored x86-64 instruction bytes. Python places data and label offsets, packs the image, signs test media and performs external verification. The guest uses no assembler, compiler, external browser, host scripting runtime or host DOM service.

| Bound | v14 | v15 |
|---|---:|---:|
| Shared records | 1,024 | 2,048 |
| Fixed extra metadata and rollback pages | 32 | 54 |
| Record and rollback pages on demand | 0–256 | 0–512 |
| Maximum executable mapping | 312 KiB | 312 KiB |
| Maximum packed extension | 252 KiB | 252 KiB |
| Signed package | 115,257 bytes | 117,320 bytes |

Use this profile's resident image and distribution together. The PZXO0001 manifest in the signed 74,240-byte head binds the packed extension. The installer uses the existing distribution and work-bank locations, verifies the inactive copy before publication and checks the selected bytes again at launch. A separate user page table holds rollback records. The resident retains frame ownership, clears pages through a supervisor alias and exposes only private RW/NX record mappings. Browser execution continues from signed RX pages.

The [collector](heap44o.py) walks roots, DOM links and the hidden typed links of multi-record snapshots. After sweeping, it finds the last occupied slot and returns complete unused chunks down to a minimum of 64 slots for an active heap. Collection leaves live handles in place. An [event](events44o.py) preserves its original rollback allocation until completion. Failure restores the snapshot and requests the original page count.

## DOM and JavaScript

- Element and document queries support a tag or wildcard with up to eight total tag, ID and class tests. Element queries visit descendants in tree order. The same matcher supports `matches` and `closest`. Selector lists, combinators, attribute selectors and pseudo-classes remain outside this grammar.
- `querySelectorAll` returns a static sequence. It keeps references to the original nodes after removal. Each record holds up to 60 handles and a traced continuation. Indexing, `item` and `length` are supported. Out-of-range bracket access maps to null in this interpreter. Snapshot writes are refused.
- Arrays support `at`, single-item `unshift`, `shift`, `reverse` and shallow `slice` with signed indices. Empty shifts and invalid array indices are refused. Strings count UTF-16 units. Assigning a null result to `textContent` clears children, while concatenation preserves the string conversion.
- [Tree rules](html44o.py) handle rich select content, table recovery and processing instructions with simple targets. A 4 KiB live string store, 356-byte inline payload, 60-item ordinary arrays, 32 document bindings and a statement budget still constrain applications.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures.

```sh
(cd os44o && sha256sum -c SHA256SUMS)
python3 -Bu os44o/sign44o.py
python3 -Bu os44o/evidence44o.py
python3 -Bu os44o/packet44o.py
python3 -Bu os44o/script44o.py
python3 -Bu os44o/actions44o.py
python3 -Bu os44o/visits44o.py
python3 -Bu os44o/audit44o.py
python3 -Bu os44o/interactive44o.py interactive-run
python3 -Bu os44o/guard44o.py
python3 -Bu os44o/ceiling44o.py
python3 -Bu os44o/integrity44o.py
python3 -Bu os44o/readback44o.py
python3 -Bu os44o/direct44o.py direct-run
python3 -Bu os44o/large44o.py large-run
for mode in book disk images bad
do
  python3 -Bu os44o/regression44o.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44o/check44o.py r12.der r13.der
python3 -Bu os44o/verify44o.py public-run
python3 -Bu os44o/open44o.py --capture manual info.cern.ch httpbin.org/html
```

## External references

Install html5lib 1.1 and Playwright in the host test environment. Provide a Chromium executable named `chromium` on PATH. The [tree comparison](oracle44o.py) disables page scripts and excludes CSS pseudo-elements. The [script comparison](interop44o.py) runs generated test pages offline, using a fresh document for each sample. A strict comparison returns a nonzero exit status for differences. The html5lib matrix is expected to report the [recorded mismatches](matrix.log).

```sh
python3 -Bu os44o/interop44o.py
python3 -Bu os44o/oracle44o.py --matrix --strict
python3 -Bu os44o/compare44o.py --matrix --strict
```
