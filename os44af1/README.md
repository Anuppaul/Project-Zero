# Zero Browser v37 · ZNBEE component integration

[Architecture](../research/ZNBEE.md) · [Results and limits](../research/R44-AF1.md) · [Signed application](browser.pzapp) · [SHA-256 manifest](SHA256SUMS)

[Interactive guest](metro-added.png) · [Retained closures](retention-departure.png) · [Public Google response](google-query.png)

## Execution contract

The [browser](application44af1.py) sends its engine tail through the [DBES link step](dbes44af1.py). The step extracts the digest-pinned native pz-core from the R30-R distribution, lays out three RX components with PZLAY02, invokes native inspection and checks the bytes against the independent placement. The temporary ELF is an envelope for the link step. Only its RX payload enters the signed PZAPP006 application. The [relocation ledger](edges44af1.py) records wide references after short-branch placement. No guest compiler or assembler participates.

The [direct x86-64 component](znbee44af1.py) lives inside the [existing engine](js44af1.py). ZNBEE001 precedes five signed rel32 fields relative to each field's end. In order they identify initializer recognition, callable reads, evaluation, specialized arithmetic and the exclusive end. Signed internal calls use direct branches. The directory allows independent placement verification.

An initializer such as `const scale=rate=>qty=>qty*rate;` creates an immutable function in a 512-byte pool cell. Calling `scale(2)` creates a separate bound function. Its one captured integer survives the creating call. The [collector](heap44af1.py) follows kind 25 in roots, arrays and objects. Its contents hold no managed pointers. Every call validates offset alignment, capacity and allocation tag. Each cell uses a 48-byte header and at most 58 eight-byte postfix records. The header holds count, function form, capture, specialization and two padded names. Each record holds an operation and immediate value. Result cells are transient. The four counters track parsed functions, captured functions, record evaluations and specialized calls.

The new grammar accepts one identifier per arrow, optional parameter parentheses and at most two successive arrows. Bodies accept the parameters, nonnegative decimal integer literals, grouping, unary plus, minus and complement, products, exact integer division, remainder, sums, signed shifts and bitwise operations. It inherits 15-byte names and a shared depth limit of 12. Arithmetic is signed 32-bit with overflow checks. It cannot model general Number behavior, negative zero or arbitrary lexical capture. A prebuilt routine handles exactly argument plus, minus or times capture. Other supported forms use a native record interpreter. All page values stay in data memory. There is no runtime code generation. Existing statement, event, API and CSP behavior remains in the surrounding browser.

## Reproduction

Use the full repository on x86-64 Linux with assertions enabled. The DBES step needs the [R30-R archive](../r30r/README.md) and an executable private temporary directory. The [VM prerequisites](../os44ae6/README.md) include OVMF, QEMU, swtpm 2.0, cryptography and Pillow. The public trials use the [managed trust configuration](../os44f/trust44f.py). Use fresh capture paths and public test data. Python handles external layout, signing and tests.

```sh
(cd os44af1 && sha256sum -c SHA256SUMS)
python3 -Bu os44af1/sign44af1.py
python3 -Bu os44af1/dbes44af1.py
python3 -Bu os44af1/evidence44af1.py
for t in script dynamiccheck scriptpolicy schedulecheck globalscheck packet audit wire measure coverage znbench
do
  python3 -Bu "os44af1/${t}44af1.py"
done
for t in retention metro signal google follow
do
  python3 -Bu "os44af1/${t}44af1.py" "v37-$t" >"v37-$t.log"
done
```

Use [offline reference dependencies](../os44ac/README.md#external-references) for the following comparisons.

```sh
for t in zncheck scopecheck moderncheck realmcheck dynamiccompare ordercheck policycompare
do
  python3 -Bu "os44af1/${t}44af1.py"
done
python3 -Bu os44af1/metrocheck44af1.py v37-metro.log
```

The evidence verifier checks stored receipts and raw frame hashes. Online responses, timings, random test prices and lab keys may differ between runs. The Google regression checks the recorded passive interstitial. It does not certify search results.
