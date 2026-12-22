<p align="center">
  <img src="brand/readme-logo.png" width="192" alt="Project Zero — black slashed zero">
</p>
<h1 align="center">Project Zero</h1>
<p align="center"><strong>Direct AI generation of native executables</strong></p>
<p align="center">
  <a href="ROADMAP.md">Roadmap</a> · <a href="RESEARCH.md">Research</a> · <a href="REPRODUCIBILITY.md">Reproduce</a> · <a href="licenses/README.md">Licenses</a> · <a href="CITATION.cff">Cite</a>
</p>

How far can AI take a desktop application by writing native executable bytes directly? Generation time and token cost are secondary measurements.

## PZ3 · Native text editor

[Run PZ3](pz3/README.md) · [Test report](pz3/TESTS.md) · [Experiment](experiments/PZ-003.md)

| Item | Result |
|---|---|
| Executable | 32,768 bytes, Linux x86-64, dynamically linked to GtkSourceView 4 and libc |
| Editing | Three tabs, UTF-8, undo/redo, find and replace, font and zoom controls, line numbers, dark and light themes |
| File handling | Direct path Open and Save As, overwrite checks, separate recovery drafts |
| Ubuntu desktop | 14/14 checksums matched. PZ3 opened a bilingual document on Ubuntu 26.04. |
| Automated tests | [20 GUI checks](pz3/results.txt) passed on Debian 13 with Xvfb. |

![Ubuntu 26.04 desktop with field-notes.txt open in PZ3, showing Bengali and English in dark mode](experiments/screenshots/pz3-ubuntu-26.04.webp)

### What took up space?

| Measurement | Size | Scope |
|---|---:|---|
| PZ3 executable | **32 KiB** | 32,768 bytes for the ELF file alone |
| Dependency download | 813 kB | Compressed packages fetched by APT |
| Additional dependency disk space | **4,974 kB** | APT estimate for two newly installed GtkSourceView packages |

The download and disk figures describe the same packages at different stages. Already installed libraries are excluded. [See the Ubuntu evidence](experiments/PZ-003.md#ubuntu-2604-desktop).

### How the desktop run was verified

```mermaid
flowchart LR
    A["Install GtkSourceView 4"] --> B["Verify 14 files"]
    B --> C["Launch PZ3"]
    C --> D["Inspect Bengali and English text"]
```

<details>
<summary>Run the same check on Ubuntu and inspect the evidence</summary>

From the project root, install the runtime if needed and open the fixture.

```sh
sudo apt install libgtksourceview-4-0
cd pz3
sha256sum -c SHA256SUMS
./pz3 field-notes.txt
```

[Terminal excerpt](experiments/pz3-ubuntu-26.04.txt) · [Full screenshot](experiments/screenshots/pz3-ubuntu-26.04.webp) · [Debian test procedure](pz3/TESTS.md)

The Ubuntu run establishes installation, integrity and rendering. Save As, undo/redo, replacement and crash recovery still need Ubuntu functional tests.

</details>

<details>
<summary>Compare executable sizes across all three applications</summary>

```mermaid
xychart-beta
    title "Linux x86-64 executable size"
    x-axis ["PZ-001", "PZ-002", "PZ3"]
    y-axis "KiB" 0 --> 32
    bar [2.5, 6, 32]
```

| Application | Bytes | KiB |
|---|---:|---:|
| [Addition calculator](experiments/PZ-001.md) | 2,560 | 2.5 |
| [Four-operation calculator](experiments/PZ-002.md) | 6,144 | 6 |
| [PZ3 editor](experiments/PZ-003.md) | 32,768 | 32 |

All three measurements exclude shared libraries. The applications have different features, so this chart compares file sizes only.

</details>

## Earlier applications

**PZ-001** is a 2,560-byte Linux x86-64 addition calculator. It opens a GTK 3 window and supports a terminal check. [The first CI run](https://github.com/Anuppaul/Project-Zero/actions/runs/50976837604) passed 127 terminal cases and a GUI smoke test. **A general hosted-model token and speed advantage remains unproven.** The [R3 automated benchmark engine](benchmarks/README.md#automated-r3-engine) is implemented for prospective paired trials.

## Run PZ-002 · Four-operation calculator

**PZ-002** is a 6,144-byte Linux x86-64 executable with a 20-button GTK 3 keypad, a pending operation line and keyboard input. It handles addition, subtraction, multiplication, division, decimals, sign changes and percentages.

Use a test desktop with GTK 3 and glibc 2.34+ installed. From the repository root run

```sh
sha256sum -c SHA256SUMS && ./pz002/calculator
```

Press Enter for equals, Backspace to correct an entry or Escape to clear. Operations run left to right. To replay keys without a display, run `./pz002/calculator '7/2='` for `3.5`.

[Ubuntu 24.04 CI](https://github.com/Anuppaul/Project-Zero/actions/runs/50986934735) passed 430 terminal sequences and GTK button, error recovery and keyboard checks under Xvfb. See the [PZ-002 experiment](experiments/PZ-002.md) for rounding, limitations and the [editable bytes](pz002/calculator.hex).

## PZ-002 on Ubuntu 26.04

![PZ-002 on Ubuntu 26.04 showing 1073 × 99 before equals, above the 20-button keypad](experiments/screenshots/pz-002-ubuntu-26.04.webp)

The GTK window opened on the tester’s desktop. All eight repository checksums matched and **430 of 430 PZ-002 terminal sequences passed**. See the [desktop test record](experiments/PZ-002.md#ubuntu-2604-desktop-test) for the transcript.

## PZ-002 vs C · Executable size

PZ-002 measured **6,144 bytes** on Linux x86-64. It was **65.94% smaller** than the standard GCC build (18,040 bytes) and **28.36% smaller** than the smallest of four C builds (8,576 bytes). All five executables passed the same 430 terminal sequences. These figures exclude shared libraries.

[Results and build settings](experiments/PZ-002.md#executable-size-comparison) · [C source](benchmarks/pz002-size/calculator.c) · [Benchmark script](benchmarks/pz002-size/compare.sh) · [CSV](benchmarks/pz002-size/results.csv)

## R4-A · Offline token comparison

The smaller executable took more tokens to express as editable hex. With `o200k_base`, the PZ-002 hex used **4,711 tokens** versus **1,949** for C source plus header. Base64 used **3,389**. The same ordering held under `cl100k_base`. These counts describe the saved text. Historical generation usage and speed remain unknown.

[Full results and offline instructions](benchmarks/r4a/README.md) · [Counter](benchmarks/r4a/count.py) · [CSV](benchmarks/r4a/results.csv)

## Binary-native tokenization

The [PZN1 tokenizer](benchmarks/native/README.md) encoded the unchanged PZ-002 ELF in **1,761 fixed-vocabulary IDs** or **1,248 IDs with backward references**. Both restored the exact executable. The C source plus header used 1,616 IDs with the same backward-reference profile.

These IDs are specific to PZN1. Sending the packed copy stream as Base64 still costs **2,468 o200k_base tokens**, above the 1,949-token C baseline. [Native measurements](benchmarks/native/results.csv) · [Text transport control](benchmarks/native/transport.csv)

## PZ-001 on Ubuntu 26.04

![PZ-001 on Ubuntu 26.04 with two empty inputs, Add and Clear buttons, and the initial result label](experiments/screenshots/pz-001-ubuntu-26.04.webp)

A desktop tester confirmed that the GTK window opened and addition worked. The terminal returned `Result: 40` for `25 15`. All four checksums matched and **127 of 127 terminal cases passed**. [View the desktop test record](experiments/PZ-001.md#ubuntu-2604-desktop-test).

## R6-A.1 · Native command line

[Download the Linux x86-64 CLI](framework/native/project-zero) · [Usage and byte map](framework/native/README.md) · [41 checks](framework/native/results.tsv)

The standalone 4,096-byte CLI supports byte comparison, hex export, size, header identification and protocol discovery. It runs independently of the Python MCP adapter. Native manifest decoding and MCP support remain planned.

## Active direction — Universal Binary Generation Framework

Neural model training is paused, not canceled. [R1–R5 historical evidence](research/evidence/README.md) remains available, including negative and inconclusive results. The next phase will attach a portable binary-generation protocol to existing AI systems (ChatGPT, Codex, Claude, or suitable APIs); the model must supply complete native machine-code bytes, not conventional application source. [Connect Codex, Claude Desktop or another host](framework/CONNECT.md). R6-A includes local MCP stdio and JSON tools. Desktop UI validation is pending.

| Selected research evidence | C | Direct binary |
|---|---:|---:|
| PZ-002 executable size | 18,040 B | 6,144 B |
| R4-A offline o200k tokens | 1,949 | 4,711 (hex) |
| R4-H known-target reproduction tokens | 1,382 | 1,135 |
| R4-J distinct successful apps | 6/7 | 6/7 |
| R5 bounded held-out app success | 6/12 | 12/12 |
| R5 matched successful payload + EOS | 432 | 426 |
| R5 matched median inference | 0.7130 ms | 0.5969 ms |

The rows measure different experiments and are not interchangeable. [Full evidence and limitations](research/evidence/README.md) · [New framework direction](framework/README.md).

## Roadmap

| Stage | Research milestone | Status |
| --- | --- | --- |
| PZ-001 | Addition calculator | Working prototype · paired study pending |
| PZ-002 | Four-operation calculator | Working prototype · paired study pending |
| PZ-003 | [PZ3 native text editor](pz3/README.md) | Ubuntu 26.04 launch verified · 20 Debian GUI checks |
| PZ-004 | Reusable UI components | Planned |
| PZ-005 | Direct binary maintenance | Planned |
| PZ-006 | Larger application | Planned |
| PZ-007 | Automated generation and repair | Planned |

See the [full roadmap](ROADMAP.md) for completion criteria and the [experiment record](experiments/PZ-001.md) for limitations.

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

## How the PZ-001 executable was made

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

## Repository guide

| Area | Contents |
| --- | --- |
| [PZ-002 binary](binary/pz002) · [machine code](machine-code/pz002.hex) · [pz002](pz002/) | Four-operation calculator and editable byte image |
| [binary](binary/pz001) · [machine-code](machine-code/pz001.hex) · [pz001](pz001/) | Executable, editable byte image and original paths checked for parity |
| [architecture](architecture/) · [ui](ui/) | ELF layout, memory map and interaction contract |
| [research](research/) · [prompts](prompts/) · [experiments](experiments/) | Publication policy, prospective tasks and recorded findings |
| [verification](verification/) · [tests](tests/) | Literal byte decoder, integrity and functional checks |
| [benchmarks](benchmarks/) · [methodology](METHODOLOGY.md) | Automated R3 benchmark engine, paired trial protocol, [CSV template](benchmarks/data/template.csv) and reports |
| [history](history/) · [changelog](CHANGELOG.md) | Binary revisions and project changes |
| [brand](brand/) · [licenses](licenses/) | Logo, usage policy and full license texts |

## Licensing and participation

[Apache-2.0](LICENSE) covers software. [CC BY 4.0](licenses/CC-BY-4.0.txt) covers new research documents and prompts. [CC0 1.0](licenses/CC0-1.0.txt) applies to designated original data. Read the [license map](licenses/README.md) for prior material, exceptions and branding. Historical experiments and their measured data are preserved in the research evidence index; a complete hosted-model matched study remains open.

[How to contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Notice](NOTICE) · [Citation](CITATION.cff)
