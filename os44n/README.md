# Zero Browser v14 · R44-N

[Results and outstanding compatibility work](../research/R44-N.md) · [Signed application](browser.pzapp) · [Package verifier](sign44n.py) · [Checksums](SHA256SUMS)

[![Guest route planner after a budget update](budget.png)](budget.png)

## What runs in the guest

The browser and resident service paths consist of hand-authored x86-64 bytes with explicit label references. Python places records, resolves offsets, packs static data and prepares lab signatures. The external runners create media, operate QEMU through QMP and inspect its memory and framebuffer. There is no compiler or assembler in this build. Chromium and html5lib are optional external comparison tools.

| Resource | R44-M | R44-N |
|---|---:|---:|
| Maximum executable pages | 41 | 78 |
| Maximum decoded mapping | 164 KiB | 312 KiB |
| Maximum packed extension | 104 KiB | 252 KiB |
| Shared object, array and DOM slots | 256 | 64 to 1,024 on first use and growth |
| Initial extra writable pages | 78 | 32 for metadata and undo |
| Additional writable body pages | Included above | 0 to 256 with undo |

The [loader](extent44n.py) binds the packed extension length and digest to the 74,240-byte signed head. The first 16 executable pages live in the head. A second page table admits up to 62 more. The normal image maps 30 executable pages. The distribution carries its extension at LBA 8192. The two work banks begin at 14336 and 14848. Each admits 504 sectors. The installer checks a flushed inactive bank before publishing. The resident checks it again before execution. Use the matching v14 image and distribution. The lab supports a single browser extension on this medium.

The [allocator](heap44n.py) reuses holes, then doubles capacity. Under the existing service authorization, the resident maps private data and rollback frames in pairs. Slot 63 is a temporary supervisor alias for clearing frames. The guest sees guard entries and separate RX and RW/NX pages. [Events](events44n.py) copy only committed records along with the bindings, strings and tree metadata. The collector traces typed values and links at outer statement boundaries. It compacts strings separately. A single operation can run out of room before collection. The live string store remains 4 KiB and an individual record spans 512 bytes with 356 bytes for inline content.

The [tree](tree44n.py) indexes composed markup incrementally for scripts. [HTML handling](html44n.py) covers optional end tags, selected insertion modes, namespace tracking, text and comment nodes, sibling navigation, simple queries, cloning and fragment transfer. [Character decoding](characters44n.py) uses a read-only table packed from the Python standard library's HTML entity data. All lookup, matching, numeric conversion and UTF-8 encoding run in the guest. Full HTML parsing and DOM API conformance remain open.

## Reproduce

Use the repository's x86-64 QEMU, OVMF and swtpm 2.0 lab, with Python cryptography and Pillow installed. Run from the repository root with assertions enabled. The first three commands check stored artifacts. Use fresh output directories for live captures.

```sh
(cd os44n && sha256sum -c SHA256SUMS)
python3 -Bu os44n/sign44n.py
python3 -Bu os44n/evidence44n.py
python3 -Bu os44n/packet44n.py
python3 -Bu os44n/script44n.py
python3 -Bu os44n/actions44n.py
python3 -Bu os44n/visits44n.py
python3 -Bu os44n/audit44n.py
python3 -Bu os44n/interactive44n.py interactive-run
python3 -Bu os44n/guard44n.py
python3 -Bu os44n/ceiling44n.py
python3 -Bu os44n/integrity44n.py
python3 -Bu os44n/readback44n.py
python3 -Bu os44n/direct44n.py direct-run
python3 -Bu os44n/large44n.py large-run
for mode in book disk images bad
do
  python3 -Bu os44n/regression44n.py "$mode" --capture "regression-$mode"
done
```

The managed network tests use the existing [lab proxy and trust store](../os44f/trust44f.py). The host transport test also expects the public R12 and R13 issuer files in DER format matching [the pins](../os44g/anchors.json). Live pages, issuer validity and search results can change.

```sh
python3 -Bu os44n/check44n.py r12.der r13.der
python3 -Bu os44n/verify44n.py public-run
python3 -Bu os44n/open44n.py --capture manual info.cern.ch httpbin.org/html
```

## External tree comparisons

Use html5lib 1.1 for the reference run. The Chromium run additionally requires Playwright and a Chromium binary named `chromium` on PATH. It runs offline with page scripts disabled. The ordinary regression command checks 52 fragments and the character references. The two extended runs deliberately retain differences and exit with status 1 under `--strict` if any discrepancy occurs. Inspect the recorded inputs and mismatches before interpreting a count.

```sh
python3 -Bu os44n/compare44n.py --strict
python3 -Bu os44n/compare44n.py --matrix --strict
python3 -Bu os44n/oracle44n.py --matrix --strict
```
