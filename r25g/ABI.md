# DBES Core 1.0.0-lab — native command interface
Linux x86-64, 4 KiB page profile. pz-core is one 27,264-byte self-contained native executable. Commands (exact case, argument count):
- version: display version.
- catalog: display exact embedded manifest with command protocol, component ABI, tool path/hash/size and dependency inventory.
- link1: stdin PZLAY01, stdout ELF.
- link: stdin PZLAY02, stdout ELF.
- inspect: stdin strict raw ELF or PZINS01, stdout PZINSP01.
- patch: stdin PZPAT01, stdout updated bytes.
- receive OUTPUT: stdin PZ-BGF/1 and fresh trusted caller path, native receiver's exact output behavior.
- flow: stdin PZFLOW1, stdout final inspected/maintained ELF verified against receiver.
- encode: stdin raw bytes (<=1 MiB), stdout PZIRP01.
- decode: stdin PZIRP01, stdout exact decoded bytes.
- build: stdin PZIRP01 carrying PZFLOW1 (<=1 MiB decoded request), decode into private memfd, wait for successful verified decode, seal, seek, then run exact native flow; final ELF stdout only on success. Larger raw flow requests use flow directly.

All dispatch uses exact embedded bytes pinned at build, written into CLOEXEC memfd with seals (write/grow/shrink/seal), then execveat AT_EMPTY_PATH with explicit argv and empty env. No external executable lookup, procfs, shell, compiler, assembler, Python or shared library runtime. No input code execution. Command-specific status/outputs are preserved (inspect can emit refusal report). Exit 1 invalid dispatcher usage, 125 dispatcher setup/exec or version/catalog output failure; build representation errors are 64+repr status (65..68), child signal or setup failure 125, subsequent flow statuses unchanged. Standard fds 0,1,2 must be open for tool dispatch. No self-signature check; trust and independently verify distributed executable; pinned child bytes are embedded, not filesystem paths.

For flow/build an exclusively controlled private working directory with absent .pzflow-received is required; the receiver creates this scratch file exclusively and normal success removes it. No hostile-directory race guarantee, timeout enforcement, process sandbox, physical durability, atomic publication or safe input execution claim. For receive, caller chooses stable trusted fresh output. Output I/O errors can be partial; separate authorization for reviewed executable running. Core acceptance is bounded lab functionality on Linux x86-64, not production DBES, universal generation or OS.
