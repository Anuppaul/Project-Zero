# R23-K-P · Versioned native SDK lifecycle laboratory kit

[Download archive](dist/project-zero-sdk-lifecycle-lab-1.0.0-linux-x86_64.tar.gz) · [Archive checksum](dist/SHA256SUMS) · [Release descriptor](dist/release.json) · [Kit usage](KIT-README.md) · [ABI](ABI.md) · [Research evidence](../research/R23-K-P.md)

Separate versioned distribution of the exact pinned R23-K-O native SDK lifecycle facade, native installed-kit verifier, command and component provenance manifest, exact ABIs, licensing and existing public lab signed record. Frozen R23-A archive unchanged.

```sh
./r23kp/verify.sh
python3 r23kp/pack.py verify r23kp/dist
```

The packaged verifier and lifecycle executable need no source tree, Python, compiler, or runtime shell. Installation uses a trusted archive checksum and standard external tar extraction into a fresh directory; instructions in KIT-README.md. The archive is not production-signed. Do not trust self-reported verifier bytes without an independent release pin.
