# Review trust and ledger contract

- Policy: schema PZDBES-REVIEW-LEDGER-1; frozen BJ commit
  cac04cecb02b3734b6a25a4becae6604f82dc143; gate physical-native-session;
  random 256-bit ledger ID; epoch 1; canonical DER Ed25519 SPKI keys.
  Owner fingerprint is SHA-256 of the complete canonical public DER;
  it MUST come from an independently trusted channel.
- Canonical JSON (BJ encoding), bounded records, 64-byte Ed25519 signatures.
  Signature inputs bind the schema, NUL, distinct policy/review/checkpoint
  domain, NUL, and canonical JSON payload including final newline.
- Reviews: exact contiguous sequence (1–256), policy hash, previous record
  hash (zero genesis), challenge SHA-256 and nonce, manifest SHA-256,
  PORTABLE_CONTENT or ORIGIN_NATIVE_RECHECK and explicit REVIEWED_CANDIDATE
  or REJECTED_CANDIDATE. Both gate_promoted and authenticated_physical_witness
  MUST be false. Only structurally valid BJ candidates can be reviewed;
  malformed evidence is refused, not entered as a signed rejection.
- Packet verification uses BJ's reviewed native inspectors for origin
  rechecks, or strict portable content. Stable challenge/manifest reads.
  Repeated nonce or manifest hash within the chain is forbidden. This
  is NOT proof of unique real-world events: valid portable bytes can be
  rechallenged (explicit laboratory counterexample in tests).
- Owner checkpoint: signs ledger ID, policy hash, exact sequence and head
  hash. Genesis is zero. Append requires exact current externally retained
  checkpoint. Owner may checkpoint exactly one new review after the retained
  predecessor. No overwrite, no automatic repair. Private 0700 directories
  and single-link 0600 regular files, no final path symlinks, advisory locks.
- Trust boundary: same-UID malicious process, compromised local Python,
  OpenSSL, OS, reviewer/owner key theft, signer collusion/equivocation and
  replacement of both ledger and retained checkpoint are out of scope.
  Trusted owner must protect directory ancestors and actually retain latest
  checkpoint independently. There is no distributed consensus, secure clock,
  HSM custody, key rotation/revocation or guaranteed key-memory zeroization.
  Owner key signing and reviewer independence are not human identity proofs.
- Crash or disk failure may leave an incomplete state that requires manual
  investigation; no automatic recovery or promotion. A signed checkpoint is
  not proof the owner inspected evidence. No physical witness, accessibility,
  hosted or production gate is promoted; strict acceptance exits 3.
