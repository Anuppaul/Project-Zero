# Project Zero development verification policy

Owner direction (2026-12-29): development shall not stall awaiting a
physical Ubuntu desktop test. The authorized cloud execution environment
is an acceptable primary development qualification target. Use real
execution there for all supported tests, including isolated native
execution, display-server/desktop tests, installation, rollback and
fault/recovery tests. Advance to the next development milestone once its
defined cloud tests pass; do not repeatedly request owner intervention
for a platform-specific repeat.

Treat environmental limitations as scoped test exclusions, with reasons
and alternative coverage where possible. A cloud result is real execution
evidence, but is not a claim that a particular physical machine, Ubuntu
version, hardware device, or independent reviewer was tested. Keep earlier
target-specific evidence and strict production acceptance checks intact;
no artificial witness, invented results, or automatic production
certification. Owner-machine compatibility and broader external review
can proceed independently without blocking the development queue.

The direct machine-code authoring requirement remains unchanged:
external verification/layout tooling may use Python or shell; delivered
native runtime logic must not silently migrate into those tools.
