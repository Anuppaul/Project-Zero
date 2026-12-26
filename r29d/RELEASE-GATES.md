# R29-D release boundaries

R29-D is an unsigned laboratory checkpoint, not a production release. The
embedded root and externally supplied release keys are publicly reproducible
laboratory test identities. No production key custody, trusted root
provisioning, online revocation distribution, threshold/key-escrow scheme,
credential rotation procedure or hardware-backed trust anchor is claimed. The
manager authenticates the local keyring and the local root-signed anchor in a
caller-owned directory, and the anchor binds both the keyring and the current
state, so rollback of the keyring, the anchor or an individually valid state
record alone is detected. It cannot prevent an attacker with host write access
from rolling back both the managed parent and the anchor directory together to
an older consistent keyring/anchor/state triple.

No external monotonic counter, hardware root, hostile-namespace/chroot
guarantee, physical power-loss durability, clean production dependency
attestation, hosted AI service, physical desktop/accessibility acceptance or
final fair C comparison is claimed. AppArmor was not weakened; unprivileged
bwrap/userns execution remains outside the verified matrix. Frozen RC1/RC2
archives, R29-A, R29-B, R29-C and earlier artifacts are preserved unchanged.
The master DBES and original OS goals remain open.
