# R42 · Build the next Zero OS inside Zero OS

[Results and limitations](../research/R42.md) · [Architecture](../os31/TARGET-ARCHITECTURE.md) · [Binary map](components.json) · [Checksums](SHA256SUMS)

![Generation 1 has built and verified a successor with Tally selected](preview2.png)

The launcher asks the resident to build a fresh PE32+ image from the running OS's immutable modules. The selection supplies the application identity for a new F8 shortcut. The resident emits machine code, places two driver modules, resolves their references, verifies the image and installs it in the inactive bank. It commits the bank to a separate TPM index and resets the machine. The successor includes the same builder.

This is a bounded build of the native desktop. Its inputs are the running component set, a link directory and a launcher choice. Arbitrary new component authoring, replacing the UEFI selector and production release signing are outside this profile.

## Try it on disposable media

Use the [R41 VM prerequisites](../os41/README.md) and its Linux x86-64 QEMU, firmware, swtpm and Python environment. Run with assertions enabled at the repository root. Use a fresh private directory and synthetic data. The interactive command needs a QEMU window backend.

```sh
(cd os42 && sha256sum -c SHA256SUMS)
python os42/repro42.py
lab=$(mktemp -d)/zero
python os42/media42.py prepare "$lab"
python os42/media42.py run "$lab"
```

Only `prepare` provisions generation zero. `run` opens the existing media, including after a cold shutdown. The interactive VM uses a disconnected network. Keep the whole directory private, including the release image, application disk, firmware variables, NVMe volume and software TPM. The image contains a per-lab network key. Never attach a physical drive. Start another lab in a new directory to return to the seed.

| Launcher input | Expected result |
| --- | --- |
| F1, then arrows | Pick an installed, launchable app. On a fresh [desktop](gen0.png), Down selects Goals. |
| F5 | Build and verify a [preview](preview1.png) in private RAM. No release write occurs. |
| F7 | Discard the preview and clear the image buffer. |
| F6 | With the same selection and catalog generation, rebuild, verify, install and reboot. Wait for [Gen 0001](gen1.png). Save open work first. |
| F8 | Launch [Goals](goals.png) using the shortcut emitted by the builder. The app still needs current authorization. |
| F1, F4, Enter | Install the first signed Tally package from the attached NVMe media. |
| F1, Down twice, F5, F6 | Build the next image with Tally selected, then boot [Gen 0002](gen2.png). |
| F8, Up | Run [Tally](tally.png) and increment the counter. Revoking the app invalidates the shortcut. |

For a headless demonstration, use `python os42/media42.py advance "$lab"` **once on a freshly prepared lab** in place of the first run. This sends Down, F5 and F6 and checks the three visible frames through QMP. It leaves generation one installed. It does not supply a successor, choose a bank or issue a reset. [Recorded run](media.log).

## Repeat the VM checks

Each test uses new temporary media. The four CPU runs include a local test network with an independent DTLS peer. The crash test kills its own disposable QEMU processes at two hardware breakpoints. The error test deliberately alters one byte of the disposable preview and injects a disk failure.

```sh
for n in 1 2 4 8
do
    python os42/check42.py "$n" || exit 1
done
python os42/authority42.py
python os42/errors42.py
python os42/crash42.py
python os42/binding42.py
python os41/check41.py 4
```

[repro42.py](repro42.py) re-creates the public binary slices, checks normalized seed bytes under different network profiles and replays the saved evidence. Run the VM commands above for fresh observations. No complete per-lab image, private key, firmware variable store or TPM state is distributed.

## Code and records

| Files | Role |
| --- | --- |
| [abi42.py](abi42.py), [bootstrap42.py](bootstrap42.py) | External stage-zero placement, shell byte sequences, permission routing and canonical reference directory |
| [link42.py](link42.py), [pe42.py](pe42.py), [verify42.py](verify42.py) | Literal x86-64 bytes for the resident transaction, PE writer, placement, fixups and verifier |
| [device42.py](device42.py), [boot42.py](boot42.py) | Literal ATA I/O and the UEFI selector with TPM matching |
| [dbes.bin](dbes.bin), [links.bin](links.bin), [ata.bin](ata.bin), [shell.bin](shell.bin), [selector.bin](selector.bin) | Public seed slices and UEFI application. The slices use their recorded RVAs inside the full build. |
| [lab42.py](lab42.py), [audit42.py](audit42.py), [check42.py](check42.py) | External provisioning, independent decoding and integration tests |

The build runs synchronously at a supervisor join. Expect the UI to pause during verification and disk operations. A refused preview needs a fresh F5. If the TPM operation returns an uncertain result, power cycle the lab with the same media. Boot only accepts the matching committed bank. If neither bank matches, preserve the directory for diagnosis. The lab has no automatic re-enrollment or fallback to stale code.
