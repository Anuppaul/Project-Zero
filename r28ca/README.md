# R28-CA — direct-machine-code fixed native resource guard

A new 27,980-byte static Linux x86-64 ELF, not a modification of the frozen
release. 25,357 bytes are the exact pinned R28-L dispatcher (SHA-256
972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749).
The remaining 2,623 bytes include ELF header, authored instruction bytes and
fixed profile/selector data. layout.py performs literal byte packing and
relative fixups only. No compiler or assembler, interpreter, shell, external
prlimit executable, dynamic loader or third-party runtime is used by the
guard's normal path.

The guard requires exactly one fixed selector; checks FDs 0--5; closes all
higher inherited FDs; reads the inherited soft/hard ceilings with Linux
prlimit64, rejects any requested increase, sets both limits and rereads
them exactly. Five kernel limits are applied: CPU, FSIZE, CORE, NOFILE, AS.
Sets no_new_privs. Embeds the reviewed dispatcher into a fresh executable
memfd, applies all six seals, rereads exact bytes and EOF, then execveat with
fixed argv and empty environment. Frozen dispatcher performs its existing
directory authority verification and sealed delegation. It never launches a
caller-supplied program or candidate image.

Independent external checks validate ELF headers, RX load/NX stack,
byte identity, pinned embedded payload, hex roundtrip and three altered
binary refusals. During actual runs the external parent independently opens
observed executable memfds, verifies exact SHA-256/size and seal mask 63,
reads live kernel limit values and no_new_privs, and verifies an injected
unrelated FD400 is absent. The trusted guard's own SHA-256 must be verified
by the caller; no self-authenticating or hostile same-UID claim.

15 actual case groups: normal/recovery builds and inspections, AS/FSIZE/FD
resource refusals, external stalled-input deadline, bad selectors/argv/FD,
and inherited soft/hard ceiling refusal. Authority snapshot and frozen
fixture remain exact. The external deadline test kills an owned child; the
native guard itself is exec-replacing, not a wall-time supervisor. CPU limit
is read back but CPU exhaustion is not tested. No cgroup limit or actual
production target accepted.

    ./r28ca/replay.sh /private/new-observation.json
    ./r28ca/verify.sh

Verification rebuilds exact literal bytes, checks prior source hashes,
performs real fresh fixture replay and independently audits semantic evidence.
Setup failure is bounded exit-code-only; downstream raw status is unchanged.
No native outcome envelope, global child reaping or production gate claim.
