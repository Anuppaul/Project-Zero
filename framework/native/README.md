# R6-A.1 · Project Zero native CLI

The 4,096-byte [project-zero](project-zero) file runs on Linux x86-64 with Linux system calls only. No language runtime, dynamic loader, shared library or background process is required. The complete editable image is [project-zero.hex](project-zero.hex). All application instructions and ELF fields were authored as literal bytes. Shell utilities placed bytes and text data at explicit offsets. Disassembly and tests informed manual corrections. No application source, compiler, assembler or linker was used.

## Run from the repository root

```sh
cd framework/native
sha256sum -c SHA256SUMS
chmod +x project-zero
./project-zero --help
./project-zero doctor
./project-zero contract
./project-zero inspect ../../pz002/calculator
./project-zero size ../../pz002/calculator
./project-zero compare ../../binary/pz002 ../../pz002/calculator
```

| Command | Result |
|---|---|
| help, -h, --help or no argument | Usage |
| version or --version | Release and target |
| doctor | JSON build capabilities. No host or client discovery |
| contract | JSON summary of the PZ-BGF/1 byte record format |
| size FILE | Decimal byte count from fstat |
| inspect FILE | Identify a 64-byte System V ELF64 LE x86-64 ET_EXEC header by magic, class, byte order, identity version, OS ABI, type and machine |
| compare FILE FILE | Compare size and bytes in 4 KiB blocks |
| hex FILE | Stream lowercase hex, no prefix or trailing newline |

Use stable, ordinary on-disk regular files. The tool follows symlinks and uses the initial file length. Virtual files such as procfs and concurrently modified inputs are outside scope. Inputs are opened read-only and never executed. Exit 0 means success, 1 means different files or unsupported header, 2 means usage error and 3 means file or I/O error. A closed pipe may cause SIGPIPE. Inspect identifies a header only. It does not validate segments, executable behavior or safety.

This milestone covers the standalone command interface and inspection utilities. Native record decoding, deep validation, JSON input and MCP transport belong to later phases. The existing Python bridge remains separate. Neither the bridge nor the CLI is invoked by the other.

## Byte layout

| File offsets (hex) | Purpose |
|---|---|
| 000–0af | ELF header, RX PT_LOAD and non-executable GNU stack |
| 100–160 | Process entry, exact argument matching and command dispatch |
| 190–1f4 | Message length, stdout/stderr, retry short writes, exit |
| 200–2bb | Stack buffers, read-only open, regular file check and exact reads |
| 2c0–2f4 | 64-bit size formatting |
| 300–349 | Header identification |
| 360–3cd | Block comparison |
| 400–47f | Hex conversion and streamed writes |
| 500–5af | Command records with name pointer, argc, handler and parameter |
| 600–aFF | Text, hex alphabet, command names and doctor output |
| b00–fff | Contract summary and padding |

Image base 0x400000, entry 0x400100, fixed address, no section headers. Absolute pointers in the command table use this base. The file is a zero-filled 4 KiB image with manually placed content. The final hex image is authoritative. Each line encodes 32 bytes. After edits update the checksums and rerun the checks.

## Reproduce without compilation

```sh
basenc --base16 -d project-zero.hex > rebuilt
cmp project-zero rebuilt
file project-zero
readelf -l -d project-zero
objdump -D -b binary -m i386:x86-64 --start-address=0x100 --stop-address=0x161 project-zero
```

Start disassembly at each routine boundary to avoid interpreting padding as instructions. GNU coreutils and binutils are optional inspection tools.

## Evidence

[41 test results](results.tsv) on Linux x86-64. Checks covered all commands, both calculator fixtures, a sparse file over 4 GiB, empty and truncated files, a difference at the end of a multi-block file, invalid arguments, non-regular files, write failure and hex restoration. Both checksums passed, the rebuilt image matched byte for byte and the version command worked with an empty environment. No dynamic section or interpreter was present. A syscall trace was unavailable because the test environment denied ptrace. No live desktop integration or model-speed benchmark was performed.

To repeat the recorded commands in results.tsv, prepare the fixtures below in a disposable Linux environment with unused paths. Each row runs from this directory with Bash pipefail enabled and the prefix `timeout 4 ./project-zero`. The test runner used external utility commands only. Random bytes can differ on replay.

```sh
mkdir /tmp/r6tests
basenc --base16 -d project-zero.hex > /tmp/r6rebuild
truncate -s 0 /tmp/r6tests/empty
truncate -s 4294967301 /tmp/r6tests/big
head -c 1048577 /dev/urandom > '/tmp/r6tests/random file'
cp '/tmp/r6tests/random file' /tmp/r6tests/other
printf '\x55\xaa' | dd of=/tmp/r6tests/other bs=1 seek=1048575 conv=notrunc status=none
mkfifo /tmp/r6tests/fifo
head -c 63 project-zero > /tmp/r6tests/short
head -c 64 /dev/zero > /tmp/r6tests/invalid
```
