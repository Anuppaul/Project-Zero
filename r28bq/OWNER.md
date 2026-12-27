# Next: isolated optional dependency remediation review

- Keep the original 29-version inventory as historical evidence. Do not modify cloud managed packages or trust configuration.
- Assess isolated candidate versions beginning with the reported MCP 1.30.0 and PyJWT 2.15.0 fixed-event boundaries, not an upgrade authorization or guarantee. Review upstream release/provenance and actual compatibility before selecting a candidate; account for any added dependencies.
- The owner approved the exact original 29 names/versions for OSV. Obtain new explicit permission for any changed candidate inventory before querying a service. The 34 returned public advisory IDs were retrieved as part of the approved verification.
- Investigate GHSA-gvp8-978c-rx2q separately. No fixed event in either alias record; do not infer an upstream fix. Establish an appropriate mitigation or a documented avoidance/rejection policy and test it before gate promotion.
- Obtain managed CA substitution authorization from responsible platform maintainer. Do not mistake publisher identity or CA composition for approval.
- Physical desktop, accessibility and production acceptance remain unverified.
