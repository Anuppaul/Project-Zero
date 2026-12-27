# Inspect readiness and retain evidence

From the reviewed checkout, as the ordinary authorized user:

    python3 -B r28bl/evidence_audit.py matrix --require-production

The matrix is historical, not a fresh machine preflight. Exit 3 means
production is still not accepted. Do not use it as a substitute for an
actual physical run or external review.

For a real ledger follow r28bj/OWNER.md and r28bk/OWNER.md. The owner must
retain the current signed checkpoint independently. After each review
retain the original challenge and complete BJ packet, even for a signed
rejection. Build a separate archive with private 0700 directories,
single-link 0600 files, no symlinks, and this exact layout:

    archive/
      review-000001/
        challenge.json
        packet/
          (all exact BJ packet roles)
      review-000002/
        challenge.json
        packet/
          (all exact BJ packet roles)

Transfer privately with permissions intact; the audit checks portable
content only. Do not include raw X11 credentials, private signing keys,
or unrelated data. Keep the origin packet intact separately if a fresh
origin recheck is required. An empty ledger uses an empty archive.

    python3 -B r28bl/evidence_audit.py audit /private/ledger \
      --owner-pin "$PIN" --checkpoint /owner-retained/latest.json \
      --archive /private/archive --require-production

A valid archive produces ARCHIVE_CONTENT_RECHECKED (or EMPTY_ANCHORED_LEDGER)
and strict exit 3. Evidence mismatch or missing roles returns 1. A report
does not authenticate the human reviewer or the physical witness and is
not a notarized attestation. Keep the latest checkpoint and evidence
private; do not upload them automatically.

Remaining real obligations include: owner-authorized desktop and local
display acceptance, accessibility, safe independent durability evaluation,
actual hosted-model/client provenance, independent dependency/wheel and
legal/security review, production signing/custody and final release
authorization. No unsafe power interruption is prescribed; physical
durability evaluation must use a suitable disposable, authorized target.
