# Zero Browser v36 · Larger scripts and lexical blocks

[Research](../research/R44-AE6.md) · [Signed package](browser.pzapp) · [Manifest](SHA256SUMS) · [Evidence verifier](evidence44ae6.py)

[Large script in Zero OS](signal-departure.png) · [Dynamic pricing](metro-added.png) · [Google form](google-entry.png) · [Google response](google-query.png)

The [native interpreter](js44ae6.py) shares a 65,536-step budget across statements and counted loop paths. The [scope records](scope44ae6.py) support nested blocks, local shadowing and transfer back to the parent on exit. A block has six typed bindings. Collection stays disabled during nested execution. The [exception handler](realm44ae6.py) restores the saved scope on an explicit throw. String evaluation supports statements and a bounded integer expression as a value. Enforced CSP continues to restrict dynamic evaluation.

This release implements a subset of JavaScript. General closures that outlive a frame, temporal dead zones, complete declaration instantiation, all loop environments, general eval semantics and complete browser APIs remain open. The encoding and visibility properties use fixed values for the visible UTF-8 test profile. Google Search returned a redirect notice in passive mode. Use public test data only.

## Reproduce

Use the complete repository on x86-64 Linux with the existing OVMF, QEMU, swtpm 2.0, cryptography and Pillow lab. Keep assertions enabled. The public sessions require the [managed trust configuration](../os44f/trust44f.py). Use fresh short paths for guest capture directories.

```sh
(cd os44ae6 && sha256sum -c SHA256SUMS)
python3 -Bu os44ae6/sign44ae6.py
python3 -Bu os44ae6/evidence44ae6.py
for t in script dynamiccheck scriptpolicy schedulecheck globalscheck packet audit wire measure coverage
do
  python3 -Bu "os44ae6/${t}44ae6.py"
done
for t in signal metro google follow
do
  python3 -Bu "os44ae6/${t}44ae6.py" "v36-$t" >"v36-$t.log"
done
```

Use the [external reference environment](../os44ac/README.md#external-references) for offline comparisons.

```sh
for t in scopecheck moderncheck realmcheck dynamiccompare ordercheck policycompare
do
  python3 -Bu "os44ae6/${t}44ae6.py"
done
python3 -Bu os44ae6/metrocheck44ae6.py v36-metro.log
```

The verifier checks stored logs and raw screenshot RGB hashes. Public responses and random fixture values vary. Python provides external byte layout, test origins and verification. The guest executes handwritten x86-64 records without an assembler, compiler or third-party script engine.
