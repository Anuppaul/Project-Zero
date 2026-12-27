# Read-only external evidence audit

Two separate outputs, neither a gate promotion:
- `matrix`: fixed R28-BK baseline and R28-AB ledger pins, historical file
  hashes/sizes and ten recent/historical pins. It preserves all 27 original
  rows, not merely counts. Historical status counts: 12 LAB_VERIFIED,
  4 LAB_PARTIAL, 4 BLOCKED, 5 OPEN, 1 DEFERRED, 1 NOT_STARTED. These are
  qualitative dispositions, not a release completion percentage. The
  2,993 lab baseline is 2,903 plus the 90 AB transcript groups, not a
  sum of overlapping later tests or a fresh external acceptance count.
- `audit`: independently supplied ledger, owner pin, latest checkpoint
  and private archive. Requires exact contiguous review directories
  review-000001 through review-N (maximum 256), each containing exactly
  challenge.json and packet/ with frozen BJ roles. Genesis requires
  empty archive, returns EMPTY_ANCHORED_LEDGER. All records, including
  signed rejections, must have matching candidate bytes.
- Uses BK shared lock and exact chain/anchor validation. Opens private
  archive, rejects final symlinks, traverses via held root descriptor,
  verifies complete portable candidate content twice, compares nonce and
  challenge/manifest SHA-256 against each signed record, rereads chain
  and checkpoint, and confirms the archive shape and directory metadata.
  No private key, packet copy, GUI launch, new witness or write is required.
  Portable content check invokes the frozen BJ native bundle inspector.
- Report gives recorded review decisions and original review mode,
  independent check mode PORTABLE_CONTENT, and zero current origin
  rechecks. It is a report of a bounded observation, not a signed
  attestation or proof of actual review independence.
- Same trust limits as BK/BJ: a privileged/same-UID adversary or concurrent
  uncooperative writer, compromised host/tools, attacker with signer keys,
  colluding signers, substituted stale checkpoint plus prefix, and malicious
  ancestor paths are not solved. Cooperating custody must freeze evidence
  during audit, retain the current checkpoint externally, and pin owner
  identity independently. A valid archive does not prove physical source,
  unique event, accessibility, durability or actual reviewer identity.
- Statuses cannot promote any external gate. Valid strict requests return
  3; invalid inputs return 1 without a success report. No real acceptance
  evidence is manufactured, and no OS work is implied.
