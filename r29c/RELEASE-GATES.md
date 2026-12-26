# R29-C release boundaries

R29-C is an unsigned laboratory checkpoint, not a production release. The
embedded root and externally supplied release keys are publicly reproducible
laboratory test identities. No production key custody, trusted root
provisioning, online revocation distribution, threshold/key-escrow scheme,
credential rotation procedure or hardware-backed trust anchor is claimed. The
manager authenticates the local keyring and the local root-signed anchor in a
caller-owned directory, and detects rollback of either the keyring or the
anchor alone. It cannot prevent an attacker with host write access from
rolling back both the managed parent and the anchor directory together, and it
cannot detect rollback of an individually valid state record under the
currently authenticated keyring because the anchor binds the keyring
generation and exact keyring hash, not state generation (the inherited R29-B
limitation).

No external monotonic state, hardware root, hostile-namespace/chroot guarantee,
physical power-loss durability, clean production dependency attestation,
hosted AI service, physical desktop/accessibility acceptance or final fair C
comparison is claimed. AppArmor was not weakened; unprivileged bwrap/userns
execution remains outside the verified matrix. Frozen RC1/RC2 archives,
R29-A, R29-B and earlier artifacts are preserved unchanged. The master DBES
and original OS goals remain open.
