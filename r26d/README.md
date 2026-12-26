# R26-D — Native SDK Unicode text services

A strict UTF-8 scalar counter extends the unmodified R26-B catalog. This is
a useful building block for native text editors, GUI labels and validation.
See [ABI](ABI.md), [acceptance](PLAN.md) and [research report](../research/R26-D.md).

From the repository root:
```sh
sh r26d/verify.sh
printf 'hello বাংলা 😀' | r26d/fixtures/textcount | od -An -td8
```

The independently pinned catalog digest is
`243c6a7a7c17980bca9e996b0c59ae3e5bc1c8accf1a3960ea3cbcce55e2d8c7`.
The unchanged R26-A selector accepts the extended catalog without a rebuild.
Python is solely external literal byte/relocation layout and verification.
