# Owner and reviewer workflow (external opt-in)

Do not run this with lab keys for a real acceptance claim. The owner must
establish a genuinely independent reviewer and exchange public keys through
an authenticated channel. Each role independently generates and protects
its own Ed25519 PKCS8 DER private key in its own 0700 directory, with files
0600. Example commands for each role in its own private directory:

    umask 077
    openssl genpkey -algorithm ED25519 -outform DER -out role.key
    openssl pkey -inform DER -in role.key -pubout -outform DER -out role.pub

Only public DER and agreed fingerprint may be exchanged, never private keys.
The fingerprint command merely computes a value, not authenticates identity:

    python3 -B r28bk/review_ledger.py fingerprint /private/owner.pub

With explicitly trusted PIN, owner initialization (paths are examples):

    python3 -B r28bk/review_ledger.py init /private/ledger \
      --owner-public /private/owner.pub --reviewer-public /private/reviewer.pub \
      --owner-key /private/owner.key --owner-pin "$PIN" \
      --checkpoint /owner-retained/anchor0.json

Follow BJ OWNER.md for a candidate and independently supplied challenge.
Reviewer must inspect the candidate, and use only their own private key.
The ledger and current owner-signed checkpoint can be transferred through
trusted custody; preserve private directory/file permissions. The owner
retains an independent copy of the latest checkpoint, never inside ledger.

    python3 -B r28bk/review_ledger.py append /private/ledger \
      --owner-pin "$PIN" --checkpoint /private/anchor0.json \
      --reviewer-key /private/reviewer.key --challenge /private/challenge.json \
      --packet /private/packet --portable --decision REVIEWED_CANDIDATE

Omit --portable only on the actual originating host with original inodes.
REJECTED_CANDIDATE records a refusal of an otherwise valid candidate.
Pending signed review must be returned to owner for inspection, including
the actual signed entry and matching challenge and packet. The owner then
explicitly advances the retained checkpoint:

    python3 -B r28bk/review_ledger.py checkpoint /private/ledger \
      --owner-pin "$PIN" --previous /owner-retained/anchor0.json \
      --output /owner-retained/anchor1.json --owner-key /private/owner.key

    python3 -B r28bk/review_ledger.py verify /private/ledger \
      --owner-pin "$PIN" --checkpoint /owner-retained/anchor1.json \
      --require-acceptance

Even a valid signed chain returns strict exit 3. Do not share private keys,
actual X11 cookies, or sensitive evidence in chat. The owner must independently
retain the newest checkpoint and never accept a stale anchor as current.
