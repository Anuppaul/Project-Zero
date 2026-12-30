# Expanded SDK · R30-N Linux x86-64 lab kit

[project-zero-expanded-r30n-lab-linux-x86_64.tar.gz](dist/project-zero-expanded-r30n-lab-linux-x86_64.tar.gz) · [Inventory](dist/inventory.txt) · [SHA-256](SHA256SUMS) · [Verification evidence](../research/R30-L-N.md)

![English committed text above Bengali input under composition, rendered by ime-card](ime.png)

The kit contains 168 records and 13 native applications. Six applications are new. The other seven reproduce their previous binaries with the expanded selector. The released SDK 1.1 is unchanged.

| Application | What to try | Contract |
|---|---|---|
| pz-db | Commit a transaction and reopen either snapshot | [Indexed database](database.md) |
| square-pool | Dispatch work to two processes, then cancel remaining items | [Concurrency](workers.md) |
| media-io | Round-trip RGB, BMP, PCM WAV and uncompressed AVI | [Media](media.md) |
| wayland-surface | Publish, resize and repaint shared-memory frames on a dedicated compositor connection | [Wayland](display.md) |
| ime-edit | Stage, cancel or commit English and Bengali composition | [Text input](textinput.md) |
| ime-card | Read one ime-edit state and write a two-line 384 by 128 BMP | [Kit usage](KIT.md) |

## Reproduce

Run `sh r30next/verify.sh` at repository root on Linux x86-64. The test environment needs the [R30-F prerequisites](../r30f/), [R30-G through K prerequisites](../r30gk/), libwayland-server.so.0, ICU 76, FFmpeg and FFprobe, plus /usr/bin/python3 with PyGObject and GTK 3. Tests use temporary directories, local peers, private Xorg displays, Unix socket pairs, process workers and shared memory. Run only in a lab authorized for these operations.

The build packs literal native bytes and relocations with external Python tooling. The native selector and Core produce and inspect the executables. The verification script rebuilds the archive and catalog, checks the previous 152 records, extracts the archive and tests all 13 applications. The proof covers file and pipe multimedia, a private Wayland compositor and GTK input signals through an external adapter. XWayland and full desktop text interoperability remain open.
