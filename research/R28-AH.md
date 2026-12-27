# R28-AH — native same-session source capture

Bounded cloud candidate. R28-AG replay compared independently supplied CSV with
a receipt, but did not establish same-session dataflow. New separate native
`session-capture.elf` (24,965 B), SHA-256
`732f97fd07245f2c211e90367a71c6df161e51e3facb73a9794e33adba32064a`,
captures the actual strict-v8 producer stdout in a bounded private pipe and
memory, requires EOF/raw producer zero, seals the identical capture into memfd,
rewinds and executes the exact selected consumer with that input. It requires
raw consumer zero and validates both v3 semantics and replay metrics against
the same captured bytes. A sealed output bundle is transferred to pipe/FIFO
stdout under the original absolute deadline.

| Evidence | Groups |
|---|---:|
| Same-session capture, limits, faults and bounded output | 23 |
| Actual private Xorg same-session capture/failure | 4 |
| Fresh installed native MCP authoring | 6 |
| Total | 33 |

Both selectors capture and fully transfer 3,120 rows (65,520 source bytes),
and refuse the 3,121st record without output. The first max-boundary run
exposed the frozen SDK write_all's 65,536-byte single-call bound; final
staging explicitly splits larger bundles into two bounded writes. No
modification to the frozen SDK write component. Exact native replay tool
independently recomputes the emitted proof; legacy v3 inspector accepts the
embedded receipt. Actual Xorg mixed mouse/keyboard actions generate a single
same-session bundle, and real denied export produces no bundle. Restrictive
capture read, source rewind and consumer-read failures, full/broken output,
cancellation, disconnection and cookie faults are exercised. An actual large
bundle positive output prefix before cancellation is verified and explicitly
not successful publication.

The bundle contains actual captured source, v3 receipt, PZWRPL01 record and
canonical 32-byte PZWSES01 framing. It remains unkeyed and not independently
authenticated, not a durable/atomic named file, and may be partially delivered
if output fails; discard on nonzero. No physical witness, external acceptance
promotion, compiler/assembler or change to any frozen release. 33 candidate
groups separate from the previous 2,993 supported acceptance baseline;
R28-AC external gates remain blocked.

[ABI](../r28ah/ABI.md) · [README](../r28ah/README.md) ·
[Capture/fault groups](../r28ah/tests.txt) · [Private Xorg](../r28ah/xorg.txt) ·
[Installed author](../r28ah/author.txt) · [Replay](../r28ah/verify.sh).
