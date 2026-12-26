# R29-B release boundaries

R29-B is an unsigned laboratory checkpoint, not a production release. The
embedded root and externally supplied release keys are publicly reproducible
laboratory test identities. No production key custody, trusted root provisioning,
online revocation distribution, threshold/key-escrow scheme, credential
rotation procedure or hardware-backed trust anchor is claimed. The manager
authenticates the local keyring file but cannot prevent an attacker with host
write access from rolling back the entire private parent together with its
keyring/state.

No external monotonic state, hardware root, hostile-namespace/chroot guarantee,
physical power-loss durability, clean production dependency attestation,
hosted AI service, physical desktop/accessibility acceptance or final fair C
comparison is claimed. AppArmor was not weakened; unprivileged bwrap/userns
execution remains outside the verified matrix. Frozen RC1/RC2 archives and
R29-A/earlier artifacts are preserved unchanged. The master DBES and original
OS goals remain open.
