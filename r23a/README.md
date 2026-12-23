# Project Zero SDK laboratory profile 1.0.0

One reproducible Linux x86-64 bundle of selected byte-authored components: authenticated authority/cache/consumers, static storage, and pinned networking image/loader/resolver. This is a lab release profile, not production-ready. No compiler or assembler invoked by packaging.

```sh
python3 r23a/pack.py build r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz
python3 r23a/pack.py verify r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz
python3 r23a/pack.py extract r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz /path/to/new-directory
python3 /path/to/new-directory/tools/smoke.py
bash r23a/verify.sh
```

The external pinned catalog is the trust input; verification checks exact complete archive, not a self-asserted manifest supplied by an unknown bundle. Extract only into nonexistent directory under a caller-controlled parent. No global install. Smoke uses publicly reproducible lab test keys only, never real credentials. Detailed [ABI](ABI.md), [dependencies](DEPENDENCIES.md), [profile catalog](profile.json) and [report](../research/R23-A.md).

Real named listener is deliberately excluded; test-only checkpoint executables, secret keys and host libraries are not bundled. Runtime commands retain their original distinct contracts. The package does not yet supply a universal native installer, production SDK guarantee, or operating system.
