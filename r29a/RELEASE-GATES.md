# R29-A release boundaries

R29-A is an unsigned laboratory checkpoint, not a production release. It pins
one publicly reproducible test public key and does not supply key custody,
rotation, revocation, production signing credentials or a trusted bootstrap of
the key itself. Old symmetric HMAC states and managers fail closed rather than
migrating in place.

No external monotonic state, hardware root, hostile-namespace/chroot guarantee,
physical power-loss durability, clean production dependency attestation,
hosted AI service, physical desktop/accessibility acceptance or final fair C
comparison is claimed. AppArmor was not weakened; unprivileged bwrap/userns
execution remains outside the verified matrix. The master DBES and original OS
goals remain open.
