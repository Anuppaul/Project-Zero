# Project Zero

Can the same AI produce a working native application with fewer tokens and less time by emitting executable bytes directly? **PZ-001** is the first experiment, a two-input addition calculator for Linux x86-64.

| Measurement | Status |
| --- | --- |
| Direct executable | 2,560 bytes, dynamically linked |
| Tokens per working application | No paired trials yet |
| Time to working application | No paired trials yet |

## Run PZ-001

Use a Linux x86-64 desktop with glibc 2.34+ and GTK 3. On Ubuntu 24.04 the GTK runtime package is `libgtk-3-0t64`. Review the bytes before running experimental software. From the repository root run as an ordinary user in a disposable test environment.

```sh
sha256sum -c SHA256SUMS && ./pz001/calculator
```

Enter one to nine decimal digits per field. **Add +** displays the sum. **Clear** resets both entries and the result. Negative numbers, spaces, decimals and empty fields are invalid. The largest sum is 1,999,999,998.

For a display-free check, pass exactly two arguments. This uses the same parser and addition routine as the window. GTK still needs to be installed.

```sh
./pz001/calculator 25 15
# Result: 40
python3 tests/check.py
```

## How the executable was made

[calculator.hex](pz001/calculator.hex) is the editable byte image. Each line gives a hexadecimal file offset and literal bytes. Gaps are zero bytes. The ELF header, program headers, relocation, instructions, branch offsets and data addresses were specified directly. A byte writer copied the bytes, and a hex dump utility encoded API names. Disassembly and test runs informed manual byte corrections. No application source, assembler, compiler or build-time linker was used for this artifact.

Linux loads the existing system libraries at runtime. GTK draws the widgets. The calculator implements input validation, addition and event handling in its own machine code. Python is used only for independent verification and measurement. This prototype uses fixed addresses, has no PIE, and is experimental.

| File offset | Contents |
| --- | --- |
| 0000–02ff | ELF metadata and dynamic loader information |
| 0300–04ff | Symbol lookup, mode selection and GTK window setup |
| 0500–059f | Add and Clear callbacks |
| 05a0–066f | Decimal parser, sum and result formatting |
| 0670–06ff | Terminal mode and process exit |
| 0700–09ff | API names and interface text |

Inspect the sectionless file with `readelf -l -d pz001/calculator` and `objdump -D -b binary -m i386:x86-64 --start-address=0x300 --stop-address=0x47d pz001/calculator`. Restart disassembly at each routine boundary to skip padding.

## Research

Read the [paired trial protocol](benchmarks/README.md) before recording results. This development session included revisions and has no complete token or timing trace. It is excluded from the comparison. Executable size alone cannot establish token savings.

The repository includes the editable bytes, executable, verification tools and measurement protocol. Publish failures alongside successful trials and remove credentials and private data from records. System libraries and model weights are external. See [LICENSE](LICENSE) for Apache-2.0 terms covering the original project material.
