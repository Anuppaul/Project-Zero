# Reproduce actual external wheel evidence

From the dedicated Project Zero checkout, as the ordinary user:

    umask 077
    RUN="$PWD/dependency-review-$(date +%Y%m%d-%H%M%S)"
    mkdir -m 700 "$RUN"
    python3 -m pip --isolated --no-cache-dir download --no-deps \
      --only-binary=:all: --index-url https://pypi.org/simple \
      --dest "$RUN" certifi==2026.10.19
    WHEEL="$RUN/certifi-2026.10.19-py3-none-any.whl"
    python3 -B r28bm/dependency_review.py wheel "$WHEEL"
    python3 -B r28bn/installed_compare.py "$WHEEL" --require-external

The final command observes your own installed certifi 2026.10.19 only.
A different version is refused. A valid comparison returns 3, not
acceptance. No certificate or installed package is changed. For the
frozen cloud snapshot replay where identical environment is available:

    ./r28bn/verify.sh --new-only --wheel "$WHEEL"

Independent publisher verification can be attempted on an authorized
network using an isolated scratch virtual environment:

    python3 -m venv "$RUN/verify-env"
    python3 -m pip --isolated --no-cache-dir download --no-deps \
      --only-binary=:all: --index-url https://pypi.org/simple \
      --dest "$RUN" pypi-attestations==0.0.32
    printf '%s  %s\n' \
      ec7bc5919783964a2b4605fc10e2167a2031daa1efbc04bfadc4a653cda480e6 \
      "$RUN/pypi_attestations-0.0.32-py3-none-any.whl" | sha256sum -c -
    "$RUN/verify-env/bin/python" -m pip --isolated install \
      --only-binary=:all: --index-url https://pypi.org/simple \
      "$RUN/pypi_attestations-0.0.32-py3-none-any.whl"
    "$RUN/verify-env/bin/python" -m pypi_attestations verify pypi \
      --repository https://github.com/certifi/python-certifi "$WHEEL"

Dependencies are external verification tools, not DBES runtime; their
resolution may vary. Stop on network or trust errors rather than weakening
checks. Independent reviewer must obtain managed-installation authorization;
no automatic gate promotion even if publisher attestation verifies.
