# Project Zero — remaining external acceptance handoff

This is a release gate inventory, not an owner signature, deployment permission or production release. Existing authorized local tests may be run without sharing secrets. The next work is **external evidence**, not more nested native wrappers.

1. **Physical desktop / accessibility / actual local display path**: authorized Ubuntu target, independent reviewer; use the corrected R28-AC-FIX collector and reviewed R28-BJ/BK/BL evidence protocol. Prior physical attempt opened the GUI but reported incorrect aggregate, so no passing receipt was established. Do not bypass xauth or sandbox policy. Preserve exact expected report and independent accessibility/WM evidence. For local-path lab verification on an authorized capable host, use `./r28u/verify.sh --new-only --require-local`. If blocked, preserve the blocker.
2. **Physical durability**: independently reviewed safe disposable-image/device evaluation of the storage/publication contract and crash transitions. Cloud syscall fault injection is not physical power failure; do not interrupt a production disk or host. No KVM device in this cloud probe; actual target capability and authorization required.
3. **Signed acceptance, production signing and authorization**: actual owner-defined trust root, independent reviewer, signature/revocation/freshness policy and owner-retained checkpoint. Use R28-BJ/BK/BL owner protocol. Never share signing keys, raw X11 cookies or live credentials; no self-issued synthetic production authority.
4. **Optional managed dependencies / SBOM / legal-security review**: historical exact wheel/package provenance and historical OSV screen are not ongoing security or legal clearance. Resolve CA substitution authorization and unverified upstream tag signature with independent review, assess actual deployed target, wheel closure, license obligations and vulnerability applicability. Separate explicit managed-change authorization and real target backup/restore and service health drill. No new OSV disclosure or network scan in CO.
5. **Hosted provider / actual supported client**: actual supported Codex thread result and independently reviewable real hosted-model generation telemetry/provenance. Local protocol replay is not provider generation.
6. **Target characterization and final comparisons**: matched independent physical latency/CPU/resources/reliability comparisons, with actual workload, hardware, model/token accounting and limitations. Final comparison deferred until functional acceptance. Original binary-authored OS is not started by this qualification.

For the new marked release rehearsal, use [R28-CN owner guide](../r28cn/OWNER.md), which only stages a fresh isolated control/runtime tree and emits unsigned compatibility observations. Do not substitute the resulting record for independent owner evidence.

The consolidated matrix can be printed with:

```sh
python3 -B r28co/matrix.py --require-production
```

Exit 3 is expected and means NOT_ACCEPTED. For a fresh full CA..CN replay use `./r28co/verify.sh`; for just stored evidence/hash/matrix validation use `./r28co/verify.sh --evidence-only`. Strict mode adds `--require-production`; no external gate is silently passed. Follow each gate's next_evidence in acceptance.json. Keep original private owner packets and checkpoints outside repository; no automatic upload.
