# R23-B native extracted SDK integrity verifier

Static Linux x86-64 executable, 4,877 bytes, no shared libraries or Python runtime needed for ordinary verification.

From the repository root:

```sh
python3 r23a/pack.py extract r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz /path/to/new-directory
./r23b/verify-profile /path/to/new-directory
echo $?
bash r23b/verify.sh
```

Keep the trusted verifier **outside** the extracted tree. Exit 0 means the frozen R23-A profile and exact tree matched the observed checks; 1 wrong argument count; 2 rejected/I/O/kernel policy failure. No output by design. See [ABI](ABI.md) and [report](../research/R23-B.md). This is not publisher signing, atomic snapshotting, executable launch, or an installer.
