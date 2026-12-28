# R28-CA: Direct-machine-code fixed native resource guard

New 27,980-byte literal static x86-64 resource guard embeds exact 25,357-byte frozen dispatcher; direct prlimit64 soft/hard set-and-readback with no inherited ceiling raise, close unrelated FDs, no_new_privs, sealed byte-exact memfd handoff to fixed authority only. No external prlimit in normal launch. 15 actual case groups and 10 evidence groups, three altered binary refusals, independently verified live memfd digests and six seals, exact fresh replay and unchanged authority. External deadline test only; CPU exhaustion, native wall supervision and production remain unaccepted.

- [ABI](../r28ca/ABI.md)
- [Scope and replay](../r28ca/README.md)
- [Literal executable](../r28ca/dbes-resource-guard)
- [Observed results](../r28ca/observation.json)
- [Verification](../r28ca/verify.txt)

Next: native bounded deadline supervisor and independently verified actual child outcome receipt, preserving original frozen release. Production NOT_ACCEPTED.
