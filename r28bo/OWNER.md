# Replay the actual publisher result

Use a private dedicated Project Zero working directory and the exact
published certifi wheel verified in BN. Follow r28bn/OWNER.md to build
the external isolated pypi-attestations tool environment. The exact
policy additionally requires all 29 versions in
r28bn/attestation-tool-inventory.json, so dependency resolution on another
date may differ. Do not modify your managed packages to match.

The saved public provenance is pinned. A fresh copy can be retrieved
from the official endpoint with ordinary HTTPS:

    curl --fail --location --proto '=https' \
      'https://pypi.org/integrity/certifi/2026.10.19/certifi-2026.10.19-py3-none-any.whl/provenance' \
      --output "$RUN/provenance.json"
    printf '%s  %s\n' \
      4997ec42b83bd72c5379b4b1aabeb3fa440947e3dbd6a0bd36788bfa836f0ace \
      "$RUN/provenance.json" | sha256sum -c -

Stop if the pin fails; review any upstream provenance variation
independently. Run the official CLI using the exact acquired wheel:

    "$RUN/verify-env/bin/python" -m pypi_attestations verify pypi \
      --repository https://github.com/certifi/python-certifi \
      --provenance-file "$RUN/provenance.json" "$WHEEL"

Then the stronger local exact policy:

    "$RUN/verify-env/bin/python" -B r28bo/publisher_verify.py "$WHEEL" \
      --provenance "$RUN/provenance.json" --require-external

Valid strict output is PUBLISHER_ATTESTATION_VERIFIED with process
exit 3, because installation authorization and external acceptance
remain blocked. A trust/network/input failure exits 1 without a
success report. Never disable TLS or drop policy/trust checks.
The actual online regression may be run with:

    ./r28bo/verify.sh --new-only --wheel "$WHEEL" \
      --verifier-python "$RUN/verify-env/bin/python"

Default offline regression validates recorded reports, not fresh
cryptographic trust. The signed publisher does not authorize a
managed installation's CA symlink. No production acceptance.
