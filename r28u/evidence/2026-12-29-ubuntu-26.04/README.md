# Local display-path qualification on Ubuntu 26.04

On 2026-12-29, the R28-U local-path checks passed on Ubuntu 26.04
x86-64 with 4 KiB pages. The two subgates passed all 32 groups.

| Subgate | Passing groups | Transcript |
| --- | ---: | --- |
| Authenticated Xorg over an actual filesystem Unix socket | 23 | [local.txt](local.txt) |
| Filesystem Unix-path peer | 9 | [path.txt](path.txt) |

The run used the frozen R28-T v4 and R28-U v5 ELF fixtures and the
existing R28-U test scripts. Xorg ran with TCP disabled inside private
user, network and mount namespaces. Ubuntu's
`xserver-xorg-video-dummy` package (version `1:0.4.0-1ubuntu1`) was
extracted to a temporary directory and loaded by that private server.
The peer test ran in a separate private user and network namespace.

These are the exact three role files from the local R28-AB
`actual-local-display-path` candidate. The verifier reported
`integrity=VERIFIED` and `review=INDEPENDENT_REVIEW_REQUIRED`.
The result covers the local transport subgates. Physical desktop and
production acceptance remain pending.

[Machine-readable result](local-gate.json) · [R28-U report](../../../research/R28-U.md)
