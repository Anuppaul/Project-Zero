# R28-J acceptance plan

1. Keep existing R28-F/G/H/I and R27-B/R29-D evidence and release
   artifacts unchanged. New literal native manager only.
2. Shared lock admission with operation-lifetime FDs surviving the
   exact sealed Core/SDK exec; no external native supervisor.
3. New effective signed snapshot selector to correlate independent
   state/keyring/anchor receipt. No authority mutations.
4. Optional host per-call transaction using anchored descriptions,
   all subcalls freshly admitted, descriptor-relative no-replace save,
   generation and whole-snapshot receipt.
5. Replay prior native/host matrices and test actual blocked native
   input/output, simultaneous native tools, failed R28-H rollback
   and keyring writers, exit/SIGKILL release, deactivation, low FD
   limit and effective pending anchor. Test concurrent actual MCP
   same-digest save, inter-subcall pauses, host contention, timeout
   refusal cleanup, manager hash tamper, rotation receipts.
6. Deterministic ELF/hex and matrix replay, exact remote tree
   verification, no production or physical gate waiver.
