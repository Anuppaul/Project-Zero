# External public provenance and scope

- Official provenance endpoint:
  https://pypi.org/integrity/certifi/2026.10.19/certifi-2026.10.19-py3-none-any.whl/provenance
  10,005 bytes retrieved using normal HTTPS curl, SHA-256
  4997ec42b83bd72c5379b4b1aabeb3fa440947e3dbd6a0bd36788bfa836f0ace.
  Exact [public provenance](provenance.json) retained for replay.
- Official docs https://docs.pypi.org/attestations/consuming-attestations/
  and https://docs.pypi.org/attestations/publish/v1/ describe a
  PyPI publish attestation, not necessarily a trustworthy package or
  independently reproducible build. The observed predicate is publish v1,
  not a SLSA build provenance claim.
- Actual exact wheel and 11 hashed members already verified in BN.
  The official CLI with --repository and --provenance-file succeeded on
  those wheel bytes, without --offline or --staging. The separate
  exact-policy wrapper uses official public policy classes and
  Attestation.verify with production/online mode. It does not claim an
  independently implemented cryptographic verifier or independently
  audited trust-root freshness/cache internals.
- [Publisher observation](publisher-observation.json): exact signed
  subject, issuer, workflow SAN, repository, ref and commit; other checked
  policy values are in publisher_verify.py. Declared environment release
  is publisher metadata, not separately validated by our explicit policy.
- GitHub public ref and annotated tag object:
  https://api.github.com/repos/certifi/python-certifi/git/ref/tags/2026.10.19
  https://api.github.com/repos/certifi/python-certifi/git/tags/39e296825d323aa1c8e998ffd9cc57fe22514a24
  Both resolve to commit 662df63d7906df66f1f07c0751a3dfe9da14d914.
  Tag object's GitHub signature status is false, reason bad_cert.
  [Tag observation](tag-observation.json) is not Git tag authentication.
- Verifier tool wheels/versions are the existing isolated BN inventory;
  all 29 recorded versions reconfirmed. Transitive verification tool
  dependencies are not independently publisher-attested by this task.
  No real installation authorization, physical/hosted or production
  acceptance is inferred.
