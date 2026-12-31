# R40 · Native application packages

[Architecture](../os31/TARGET-ARCHITECTURE.md) · [VM evidence](../research/R40.md) · [Binary layout](components.json) · [Checksums](SHA256SUMS)

![QEMU desktop running Tally v2 and Thermal together](running.png)

The launcher now installs independently signed native applications from a dedicated NVMe volume. The guest verifies the publisher, identity, executable layout and requested rights. It also owns the catalog, launcher, isolated execution, update, withdrawal and removal paths. Tally and Thermal arrive as separate files. Neither client is built into the resident.

## Start a disposable lab

Use the [R39 environment](../os39/README.md) with Linux x86-64, QEMU TCG, OVMF, swtpm, user networking, OpenSSL 3, Python 3 with assertions enabled, cryptography, Pillow, fontTools and the [R38 devices](../os38/README.md). Run from the repository root. Use synthetic data. The interactive command requires a QEMU display backend.

```sh
(cd os40 && sha256sum -c SHA256SUMS)
lab=$(mktemp -d)/desktop
python os40/media40.py prepare "$lab"
python os40/media40.py check "$lab"
python os40/media40.py run "$lab"
```

Prepare boots the native provisioning image into a fresh directory and adds the desktop files and removable package fixture. Check compares the fresh launcher with [reference pixels](launcher.png). Use it before changing the installed catalog. Run reuses the work disk, firmware variables and software TPM. Keep them together. The helper provisions an ephemeral R39 peer and removes the temporary ESP on orderly exit. Any ESP left by a host crash contains the private lab session key.

### Try the full lifecycle

1. In the launcher, press **F4** for Packages. Check the [signed preview](verify.png). **V** reads and verifies again. **Enter** reads the medium again, checks the selection against the preview and commits it. A successful change returns to the launcher.
2. Install slot 1, then open Packages again, press Down once and install slot 2. The [launcher](installed.png) lists Tally and Thermal alongside Notes and Goals. Highlight a name and press Enter. **F10** searches names. **F1** reopens the launcher. Up and Down adjust the active client, **F7** resets it, and Escape closes it when the app owns the keyboard.
3. Close Tally and install slot 3. Tally now changes by five per press. Updates and removal are refused while the target runs. Other clients can stay open.
4. Open Packages and press **I**. Installed slots start at 4 because the first three records belong to the platform. Use Up and Down to select an identity. **R** then **Enter** [revokes the current release](revoked.png) and retires any live copy. **Delete** then **Enter** removes it. Escape cancels. **M** returns to the distribution medium.
5. Reapplying v2 is refused even after removal. Slot 4 installs v3. Slot 5 applies the [root-signed policy](policy.png) revoking publisher 2 across all its releases. This is irreversible within that lab. Slot 6 then fails verification. Thermal remains eligible under publisher 3.

| Media slot | Signed record | Purpose |
| --- | --- | --- |
| 1 | [tally1.pzapp](tally1.pzapp) | Counter in steps of 1 |
| 2 | [thermal.pzapp](thermal.pzapp) | Celsius to whole Fahrenheit, rounded down |
| 3 | [tally2.pzapp](tally2.pzapp) | Steps of 5 |
| 4 | [tally3.pzapp](tally3.pzapp) | Steps of 10 |
| 5 | [revoke.pzkeys](revoke.pzkeys) | Root policy epoch 3, mask 2 |
| 6 | [tally4.pzapp](tally4.pzapp) | Steps of 20, blocked after the policy change |

With the VM closed, replace the distribution slots in the desired order. The first 64 sectors including R38 drafts and the tail outside the 16 slots remain intact. This operation only stages input. The user still selects and approves changes inside the guest.

```sh
python os40/media40.py stage "$lab" os40/thermal.pzapp os40/tally1.pzapp
```

## Publish another application

[Publisher tooling](publisher40.py) lays out already authored machine bytes and verifies a detached signature. It takes no private key. [The independent publisher test](independent40.py) is a working example with new disposable trust material and a fresh app identity. The private keys for the checked-in fixtures were discarded.

- Use a publisher slot from 2 through 8, a publisher-local number from 1 through 1,048,575 and a nonzero unsigned 32-bit version. The high 12 identity bits are 0x400 plus the publisher slot. A publisher cannot update another slot's identity. Titles are 1–12 printable ASCII bytes, with no leading space. Check the numeric identity and publisher because titles need not be unique.
- The v6 record has a 256-byte header, a 64 KiB RX area, a 4 KiB RO/NX area, a 4 KiB RW/NX area and a 256-byte signature. Supply nonempty RX and RW segments. The tool prefixes the RO payload with a 20-byte identity, PZ40 tag and space-padded title. The entry is an offset within actual RX. Unused bytes must be zero.
- Use VA 0x8000000000 plus offsets 0x4000, 0x14000 and 0x15000 for the three segments. The private page at VA + 0x1000 holds generation, slot and identity at offsets 0, 16 and 24. See [client byte placement](distribution40.py) for the desktop calls and [R36 controls](../os36/README.md). UI bit 8 is required. Network bit 16 additionally needs an explicit foreground grant. The two shipped clients request only 8.
- For example, the following commands lay out publisher 2's local app 17 and seal a publisher-supplied signature. Sign the entire body offline with RSA-2048, exponent 65537, PKCS#1 v1.5 and SHA-256. Supply the standard big-endian signature and the 256-byte little-endian public modulus. The sealed wire signature uses little-endian order.

```sh
python os40/publisher40.py app 2 17 1 8 0 Example rx.bin ro.bin rw.bin app.body
# Sign app.body offline to produce app.sig
python os40/publisher40.py seal app.body app.sig publisher.le example.pzapp
```

For a new trust domain, use `prepare "$lab" --trust "$public"` on a fresh lab. Supply root.le and two root-signed policies named keys0001.pzkeys and keys0002.pzkeys in the public directory. Create the bodies with `publisher40.py policy EPOCH MASK OUTPUT MODULUS...`, then use the same detached seal procedure with the root. Epoch 1 must contain only the platform modulus, the second element of the keys array in [public.json](public.json) decoded from hex. Epoch 2 appends one or more publisher moduli. Both start at mask zero. Stage signed apps after preparation. Later policy updates go through Packages. They must advance exactly one epoch, retain existing key positions and preserve all prior revocations. Bit zero is reserved for the platform and cannot be revoked here.

## Verify

```sh
python os40/repro40.py
for n in 1 2 4 8
do
    python os40/check40.py "$n" || exit 1
done
python os40/independent40.py
python os40/crash40.py
python os39/check39.py 4
```

The first command reconstructs the [registry code](registry.bin), [desktop manager](shell.bin), signed files, image template and reference disk states. The component slices require the linked resident layout. The remaining commands boot actual VMs. The checks send keyboard events and observe QMP, frames, disk, page tables and TPM state. The interruption test stops disposable QEMU processes at the TPM publication boundary.

This is a bounded VM profile. The catalog supports 32 identities including three platform rows, 14 simultaneous runtime slots and up to eight publisher positions including the platform. Removal leaves the title and version floor, consumes its identity row and does not securely erase previous bank bytes. The test root and VM host are trusted. Physical hardware, production trust enrollment, network marketplace distribution, native self-hosting and compatibility with foreign application formats remain outside this gate.
