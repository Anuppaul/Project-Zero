# R23-C native sealed static-component launcher

3,065-byte static Linux x86-64 ELF, no Python or shared library runtime for launch. Six pinned R23-A static executables only. Keep launcher outside extracted SDK.

```sh
./r23c/launch-static /path/to/extracted-sdk store-check /path/to/private-store
./r23c/launch-static /path/to/extracted-sdk local-exchange /path/to/pinned-image.bin < framed-input.bin
bash r23c/verify.sh
python3 r23c/test.py bench
```

The image actually executed is the post-seal hash-verified anonymous memfd, rather than the source pathname. See [ABI](ABI.md), [research report](../research/R23-C.md). Test-only launch-probe must not be used in ordinary execution. Packaging/extraction and test fixtures remain external Python tools. Not a complete security boundary or installer.
