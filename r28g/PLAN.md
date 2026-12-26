# R28-G — exact new-candidate lifecycle
Use the unchanged R28-F archive and pinned source identities. Adapt the
literal native R28-B deploy/recovery layouts, with separate fixed names,
inventory domain and 1.1 archive pins; no previous release executable or
authority changes. Exact input EOF, sealed native decoder, bounded child
deadline, compressed/expanded hash, fixed canonical USTAR offsets,
exclusive private stage, complete tree verification and fsync, explicit
no-replace publication, guarded retention/restoration of residue, and
idempotent published-tree resync after uncertain acknowledgement.
Respect 0700/0755 directory modes, exact file metadata/digests,
root and parent cooperative locking, pre/post hash file identity.
Test all leaves, directories, malformed archive and guard, collisions,
actual syscall denials and SIGKILL checkpoints, chroot native lifecycle
and current/legacy native applications; verify frozen hex and ELF.
No signing/activation or production authorization; no new C benchmark.
