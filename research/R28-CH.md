# R28-CH: Direct-machine-code cooperative writer/recovery lease

Three separate literal native leased variants: 40,291-byte integrated writer, 1,508-byte quarantine, 4,220-byte confirmation. Independently open admitted directory inode via openat dot, verify identity, exclusive nonblocking flock held through process exit; shared caller OFD cannot bypass; busy40/error41 before mutation. 21 actual isolated groups: same-OFD refusal for all three, same-inode alias, independent directory, actual live writer vs writer/quarantine/confirmation, actual paused confirmation vs writer with normal/SIGKILL release, targeted flock faults and archive recovery. Frozen components unchanged, actual /proc FLOCK readbacks, exact authority and fresh/strict replay. Advisory cooperative scope only; no writer-parent crash descendant guarantee or production acceptance.

- [ABI and scope](../r28ch/ABI.md)
- [Replay](../r28ch/README.md)
- [Literal leased writer](../r28ch/dbes-leased-supervised-publish)
- [Leased quarantine](../r28ch/dbes-leased-receipt-quarantine)
- [Leased confirmation](../r28ch/dbes-leased-receipt-confirm)
- [Observation](../r28ch/observation.json)
- [Verification](../r28ch/verify.txt)

Next: qualify crash-lifetime lease retention with native guardian and owned-child lifecycle containment. Production NOT_ACCEPTED.
