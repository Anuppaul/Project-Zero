# Independent dependency review on a capable host

Use a dedicated private Project Zero working directory. This workflow
does not change installed packages or trust stores. No sudo, no insecure
TLS flags, and no replacing the managed CA symlink.

    umask 077
    RUN="$PWD/dependency-review-$(date +%Y%m%d-%H%M%S)"
    mkdir -m 700 "$RUN"
    curl --fail --location --proto '=https' \
      'https://raw.githubusercontent.com/certifi/python-certifi/662df63d7906df66f1f07c0751a3dfe9da14d914/certifi/cacert.pem' \
      --output "$RUN/cacert.pem"
    python3 -B r28bm/dependency_review.py source "$RUN/cacert.pem"

Download only the exact published wheel, not an install:

    python3 -m pip download --no-deps --only-binary=:all: \
      --index-url https://pypi.org/simple --dest "$RUN" certifi==2026.10.19
    python3 -B r28bm/dependency_review.py wheel \
      "$RUN/certifi-2026.10.19-py3-none-any.whl" --require-external

The verifier authenticates neither the publisher attestation independently
nor the managed installation authorization. A matching wheel returns
status PUBLISHED_WHEEL_CONTENT_MATCH (scope) and strict exit 3, not gate
acceptance. A hash/shape mismatch returns 1. To investigate the current
installed package, use:

    python3 -B r28bm/dependency_review.py installed --require-external

That observation is specific to the installed certifi version; a different
version is refused, not judged insecure. Do not change the existing managed
environment. An independent reviewer must verify authorization for any CA
bundle substitution and assess dependency/legal/security gates. Physical
owner-session, hosted/client and production signing obligations remain open.
