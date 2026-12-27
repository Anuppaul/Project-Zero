# Independent public source observations

- Official PyPI release page: https://pypi.org/project/certifi/2026.10.19/
  (observed 2026-12-27). Listed wheel:
  certifi-2026.10.19-py3-none-any.whl; SHA-256
  42d35340cc5b9ba78e818ddbff0c5b1c2b779de448a340fd1b989f5fa8670e1b.
  Page lists PyPI-verified publishing provenance and commit
  662df63d7906df66f1f07c0751a3dfe9da14d914. This was a publisher
  metadata observation, not our independent Sigstore verification.
- Exact upstream source:
  https://github.com/certifi/python-certifi/blob/662df63d7906df66f1f07c0751a3dfe9da14d914/certifi/cacert.pem
  Retrieved via GitHub connector at the fixed ref, 238856 original ASCII
  bytes, SHA-256
  50f79f98dac192b20dbf73f35c56f0b0c557ab267ff5199d1117cc1180b70785.
  Exact size and digest equal the installed historical RECORD value.
  [Observed source report](source-observation.json).
- Managed installed file, independently re-read without modifying it:
  227873 bytes, SHA-256
  b67dce2c84359d6ba0b0ffbb980c819737cb6fc94aa85ead330ae1e957c69e69.
  Link resolves to same inode and bytes as the system CA bundle.
  [Installed report](installed-observation.json).
- No wheel binary was acquired. No independent publisher-attestation
  verification or managed environment authorization was obtained.
  Source bytes are not redistributed in this milestone; reproduce from
  the pinned upstream reference, then compare the exact source digest.
  Neither the source nor the wheel hash alone proves installation
  authorization, security compromise or release acceptance.
