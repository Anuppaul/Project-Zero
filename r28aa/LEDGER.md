# Acceptance ledger feasibility

The independent R28-X / R28-R gate ledgers remain authoritative for their
bounded research scope. R28-AA adds three app-level local evidence classes:
atomic receipt publication, exact-byte validated receipt recovery, and
independent native receipt extraction/validation. None implies production
acceptance.

| Evidence / gate | Disposition | Required evidence for elevation |
| --- | --- | --- |
| Approved image pins and both successful raw wait statuses | Local publisher verified | Trusted execution and publisher identity on authorized host |
| Report hash and canonical receipt | Local inspector verified | Authenticated signer or independent trusted acquisition |
| Atomic filename publication and recovery | Local kernel verified | Authorized filesystem and physical power-loss/restore evidence |
| Ledger integration | Feasibility only | Independent owner-approved trust root, authenticated receipt sequence and explicit gate policy |
| R28-U filesystem display | BLOCKED | Actual authorized local AF_UNIX display test |
| Physical Ubuntu desktop, AT-SPI and accessibility | Open | Owner-run evidence on real desktop |
| Actual Codex thread and hosted provider | Open | Authorized real-provider session, recorded evidence |
| Dependency integrity, SBOM/legal, production signing | Open | Reviewed provenance and authorized production signer |
| Original machine-code-native OS | Not started | DBES acceptance and separately approved research phase |

A future ledger should bind each receipt's whole-file digest, independently
observed publisher identity, gate ID, test protocol and authenticated
evidence source; distinguish lab from physical/production disposition. A
local unkeyed hash cannot establish authenticity or prevent a forged or
deleted history. Do not append an automatic acceptance row from inspection
alone; no authenticated ledger executable is delivered in this milestone.
No external gate promoted or frozen release modified. Next R28-AB:
consolidate bounded acceptance evidence and owner-run external test protocol,
rather than create another packaging layer.
