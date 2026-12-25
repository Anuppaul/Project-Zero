# Changelog

## Unreleased

- Added [R23-K-B native staged status/recovery](research/R23-K-B.md) · [Reproduce](r23kb/). 15,061-byte static literal-byte manager reuses the exact published parser and 7,942 B pinned tool references. Shared status, exclusive recover, canonical active-stage validation, safe pending cleanup and parent sync. Two integrated suites 2,117/2,113 assertions, 664 K-A regression, 38,558 parser cases and 29 independent compatibility assertions; 32 real SIGKILL trials. 480 timed launches: active-status G 50.567/47.186 vs KB 1.898/1.549 ms, active-recover G 47.271/46.511 vs KB 1.725/1.531 ms. Held-lock RSS 13,578 vs 52 KiB. External rollback retained; no physical or production acceptance.

- Added [R23-K-A native staged activation](research/R23-K-A.md) · [Reproduce](r23ka/). 15,215-byte direct-byte static activation, 7,942 B pinned embedded tool references, zero shared runtime libraries. Two 664-assertion final suites (1,328 total), 20 real SIGKILL publication-boundary trials, 24 competing-writer trials, two real lock timeouts and post-commit stdout failure; unchanged J-C consumer and external recovery/rollback verified. 240 matched timed launches: G first wall medians 122.058/132.010 vs KA 2.956/3.519 ms; replacement 135.295/108.497 vs 6.912/4.535 ms. Held-lock live RSS 13,588 vs 52 KiB. Canonical CLI, trusted namespace, no physical durability or production acceptance.

- Added [R23-J-C native absolute operation deadline](research/R23-J-C.md) and preserved [relative candidate failure](research/R23-J-C-RELATIVE.md). 15,392-byte selected literal-byte native coordinator (+873 B vs J-B) uses one absolute CLOCK_MONOTONIC timerfd for the 10-second operation budget, bounded shared-lock admission under exclusive contention and both child waits; J-A/J-B checks retained. Relative ppoll candidate retained with reproducible stale-timeout failure: two post-deadline resumes took 10,010.543/10,048.732 ms vs 3.570/1.142 ms selected (observer exit/reap). Two selected final suites each 169 parity + 245 lifecycle + 452 compatibility + 103 deadline assertions and 760 seeded cases (1,938 assertions + 1,520 cases); 24 deadline cases, four paired-race runs. 168 matched timed launches; healthy wall medians J-B 1.915/1.770 vs 1.928/1.650 ms; contention adds wall/CPU cost; live coordinator RSS 48 KiB both. No hard arbitrary-I/O deadline, rollback, physical or production acceptance.

- Added [R23-J-B native coordinator compatibility](research/R23-J-B.md) · [Reproduce](r23jb/). 14,519-byte literal-byte native coordinator (+860 B vs J-A) accepts relative parent and bounded positive ASCII decimal spellings, with exact canonical state, no-symlink path checks and direct-child death lifecycle unchanged; adds fixed best-effort coordinator diagnostics. Two final suites each 169 parity + 245 lifecycle + 330 differential assertions and 760 seeded cases (1,488 assertions + 1,520 cases total); fresh J-A 415. 14 additional H-compatible successes vs I/J-A, seven H successes intentionally refused. 40 canonical four-way groups and 40 compatibility H/J-B pairs (240 launches); canonical wall medians H 52.874/51.822 vs J-B 1.903/1.900 ms, J-A 1.934/1.809 ms; 8 live groups coordinator RSS 48 KiB for native. No repeatable incremental speed win, no full H parity or production acceptance.

- Added [R23-J-A native direct-child death lifecycle](research/R23-J-A.md) · [Reproduce](r23ja/). 13,659-byte byte-authored native coordinator (+178 B vs I) arms direct-child parent-death SIGKILL and checks parent PID before exec, resets/unblocks INT/TERM. Two final suites each 170 parity + 245 lifecycle assertions (830 total), fresh I 170; 12 H/I orphan commits demonstrated, 24 J-A real target deaths, 12 prearm refusals after resume, 12 armed stopped-child deaths. 60 matched I/J-A pairs wall medians 2.150/1.981 vs 2.076/2.048 ms; 10 live pairs coordinator RSS 48 KiB both. No repeatable speed win, no atomic revocation or physical/production acceptance; strict CLI retained.

- Added [R23-I native active-stage launch coordinator](research/R23-I.md) · [Reproduce](r23i/). 13,481-byte direct-authored static native ELF (7,942 B embedded unchanged signed tool references) replaces Python launch hot path for narrower canonical CLI. Exact committed pointer, shared lock, stage/tool identities, six-sealed verifier/launcher and native target timeout/reap. Two 170-assertion suites (340 total), 66 stage mutations, six live targets, four post-seal substitutions and two real timeouts; fresh H regression 155. 60 matched H/I pairs: wall medians 51.610/47.259 vs 1.944/1.946 ms (26.55×/24.29×); 10 live blocked-target pairs coordinator RSS 13,572 vs 48 KiB. No dynamic runtime libraries on native hot path; setup unchanged. Narrower CLI, no physical or production acceptance.

- Added [R23-H verified active-stage static launch](research/R23-H.md) · [Reproduce](r23h/). External Python consumer requires exact committed active generation/name, holds shared directory lock, verifies both tools and full profile, then executes signed six-sealed launcher; unchanged R23-C independently verifies and seals target. Two 155-assertion suites (310 total), 66 stage file mutations denied, six live target identity observations, two competing two-writer trials and two real target timeouts. Fresh R23-G regression 225 assertions. 60 matched C/H pairs: wall medians 0.666/0.674 vs 72.929/69.397 ms; added scope and substantial overhead. No new native instructions, physical durability or production acceptance.

- Added [R23-G verified staged activation and rollback](research/R23-G.md) · [Reproduce](r23g/). External Python orchestration revalidates staged tools and profile, locks the trusted parent and atomically replaces one generation/current/previous pointer. Two 225-assertion suites (450 total), 36 actual SIGKILL trials, 66 staged file mutations and 24 competing-writer trials; exact prior/next recovery and one-step rollback verified. Fresh R23-F regression 623 + 140 assertions. 60 matched F/G pairs: wall medians 117.718/100.357 vs 215.064/180.917 ms. No new native instructions, physical durability or production acceptance; single pinned release.

- Added [R23-G-ALT supplemental stage-sync and rollback evidence](research/R23-G-ALT.md) · [Reproduce](r23g-alt/). Independent alternate frozen against R23-F, reconciled after canonical R23-G. External 8,690 B orchestration additionally requests stage-data fsync and retains a reversible active/previous pair; no generation check. 238 lifecycle + 140 packaged assertions per final-format suite (1,134 across three), 45 real SIGKILL trials, 99 staged file mutations. 60 pre-staged verify/activate pairs: wall medians 65.884/62.146 vs 72.932/68.962 ms, wait4 maxRSS medians 30,068/30,400 KiB for both. No new native instructions or physical durability. Different, incompatible pointer/lock protocol; disposable parents only. Canonical R23-G retained; did not change R23-H scope.

- Added [R23-F authenticated archive private staging](research/R23-F.md) · [Reproduce](r23f/). External Python packaging orchestration integrates unchanged R23-E native sealed admission, R23-A parser with authenticated in-memory catalog and R23-B sealed verifier. New private 33-file stage (31 profile + 2 signed tools); no original release path reopen or new native instructions. 623 staging + 140 packaged assertions per run, 1,526 across two runs; all 33 injected partial writes cleaned up per run, explicit cleanup-failure residue reported. 60 matched A/F pairs: wall medians 67.643/63.027 vs 88.882/82.386 ms. No activation, atomic install, production signing or physical durability.

- Added [R23-E immutable signed-release admission](research/R23-E.md) · [Reproduce](r23e/). Two 4,272-byte byte-authored native ELFs admit and independently consume a sealed 59,326-byte signed record via SCM_RIGHTS; a separate test-only probe stops after verification. 3,577 assertions per run, 7,154 across two runs; 2,048 envelope and 973 sampled payload mutations rejected without FD per run, 12 controlled source substitutions retained originals, 2 killed producers delivered no FD. 120 matched D/admit/chain triples: wall medians 1.410/1.326, 1.453/1.473, 2.882/2.904 ms respectively. Existing lab key/libsodium, 2,596,384 B installed library files; no production signing, atomic staging or install.

- Added [R23-D signed laboratory SDK release envelope](research/R23-D.md) · [Reproduce](r23d/). 4,272-byte byte-authored native verifier approves one exact 59,326-byte release record using pinned lab Ed25519 key and four SHA-256 identities (catalog, archive, profile verifier, launcher). 3,327 assertions per run; 6,654 across two runs, including 2,048 envelope bit flips and 973 sampled payload mutations per run. 120 matched native/Python fresh process pairs: wall medians 1.704/1.654 vs 61.236/60.022 ms including interpreter startup. Reuses libsodium and R22-I SHA; 2,596,384 B installed shared-library files. Public test key only; no production signing, atomic install or use-after-verify guarantee.

- Added [R23-C-ALT supplemental sealed launch evidence](research/R23-C-ALT.md) · [Reproduce](r23c-alt/). Independent R23-B-parent two-reader alternate, reconciled after canonical R23-C. 2,317-byte launcher; 3,930 assertions per retained suite (11,790 across three), 3,668 executable-byte mutations per suite, 36 total post-seal source-substitution trials, 320 matched direct/alternate pairs and 96 live memory observations. All eight matched wall/CPU median cells slower than direct. Four-seal narrower policy, not a replacement for canonical six-target launcher; did not change R23-D scope.

- Added [R23-C native verified static-component launch](research/R23-C.md) · [Reproduce](r23c/). 3,065-byte static byte-authored launcher executes six pinned static SDK components by post-seal SHA-256 of an executable memfd then execveat of the same FD. 301 assertions per run, 602 across two runs; 18 controlled post-seal source overwrite/replacement/root-rename trials per run all executed original bytes, 72 direct sealed-FD mutation denials per run. 160 matched direct/sealed pairs; sealed wall median 0.489/0.409 ms vs direct 0.383/0.334 ms (overhead 0.106/0.075 ms). No shared runtime libraries; not an atomic tree snapshot, runtime sandbox or production acceptance.

- Added [R23-B native extracted-profile verifier](research/R23-B.md) · [Reproduce](r23b/). 4,877-byte static byte-authored ELF verifies all 31 pinned files and seven directories of the frozen R23-A extracted profile. 449 cases per run, 898 across two final-suite runs; byte-identical ELF and hex. 160 matched native/Python launch pairs: native wall medians 1.615/1.656 ms vs 31.790/31.188 ms (includes interpreter startup; ordinary oracle, not equivalent concurrent security). No runtime Python or shared libraries for verification; external extraction/testing remain. No atomic snapshot, publisher signature or production acceptance.

- Added [R23-A versioned native laboratory SDK profile](research/R23-A.md) · [Reproduce](r23a/). Versioned laboratory profile 1.0.0: 41,012-byte reproducible archive, 11 native ELFs and five raw native modules/images (87,880 payload bytes). 26/26 unchanged upstream source blobs matched; 81 packaging assertions plus 140 integration assertions on each of two independent extracted runs (361 executions, 221 distinct). All passed. No new native instructions; external Python packaging/test glue. Real listener, physical durability, stable universal ABI and production acceptance remain open.

- Added [R22-S6 broker-death recovery](research/R22-S6.md) · [Reproduce](r22s6/). Two 12,472-byte native supervisors; unchanged listener, handoff checks broker lifetime before response construction/write. 1,532 assertions passed including 690 recovery checks across 40 native checkpoint trials: 18 prior/no ACK, 18 committed/no ACK, four committed/exact signed ACK. Fresh signed query/retry/replay resolved all. 180 matched S5/S6 pairs and 40 memory observations; mixed performance. Real listener and physical durability pending; non-atomic revocation race demonstrated.

- Added [R22-S5 broker lifetime and revocation](research/R22-S5.md) · [Reproduce](r22s5/). Two 12,472-byte native supervisors; unchanged listener, handoff binds socket-derived broker pidfd and revokes admission on peer death. 842 assertions passed, including 43 lifetime checks with retained control endpoint, stopped worker, queued advance and independent worker check; committed state unchanged. 180 matched S4/S5 pairs and 40 memory observations; mixed wall results. Real listener blocked by EPERM; atomic commit-race recovery remains open.

- Added [R22-S4 native broker identity](research/R22-S4.md) · [Reproduce](r22s4/). Two 12,472-byte native supervisors; listener byte-identical to S3, handoff pins kernel broker PID/UID/GID at startup and per message. 799 assertions passed, including 24 different live PID senders at same UID/GID denied with exact state preserved. 180 matched S3/S4 pairs and 40 memory observations; mixed performance. Real listener blocked by EPERM; broker lifetime/PID reuse remains open.

- Added [R22-S3 absolute supervisor deadline](research/R22-S3.md) · [Reproduce](r22s3/). Two 12,472-byte native supervisors with absolute monotonic worker expiry and unchanged UID/signed protocol. 625 assertions passed; 12 unexpected supervisor-death trials killed/reaped workers and preserved state. Stopped-worker expiry 6.001 s, expired timer acted 0.271 ms after resume. 180 matched S2/S3 pairs and 40 memory observations; timing lower in this run, no repeatable speed claim. Real listener still blocked by EPERM.

- Added [R22-S2 per-operation native authority policy](research/R22-S2.md) · [Reproduce](r22s2/). Two 12,472-byte native supervisors with independent query/advance UID roles and unchanged signed wire. 537 handoff assertions passed (278 compatibility + 259 role); denied signed advances leave exact state unchanged. 180 matched S1/S2 pairs, S2 slower in all four wall medians and both batch CPU results. Real listener blocked by EPERM; distinct live UID processes and production acceptance remain open.

- Added [R22-S2-REPLICA supplemental resource/role evidence](research/R22-S2-REPLICA.md) · [Artifacts](r22s2-replica/). Independent S1-parent run, reconciled after canonical S2; both executables and hex artifacts have exactly identical Git blob and SHA-256 hashes. 466 separate assertions, 180 matched steady pairs, 30 startup pairs and 60 live memory observations. Contrary steady timing results vs canonical, mixed startup; no speed win. Canonical S2 and R22-S3 next unchanged.

- Added [R22-S1 persistent native authority](research/R22-S1.md) · [Reproduce](r22s1/). Two 12,472-byte native supervisor ELFs. Trusted Unix FD-handoff lab verified: 278 assertions, kernel UID gate, exact signed protocol, one worker, bounded timeout and shutdown/recovery; 180 matched Q/S1 pairs, four wall medians and both batch CPU results improved. AF_UNIX stream listener implemented but acceptance blocked by EPERM; production credentials and physical validation open.

- Added [R22-R2 authenticated native consumers](research/R22-R2.md) · [Reproduce](r22r2/). Two 12,464-byte native consumers independently authenticate fresh authority queries and compare exact read-only private cache snapshots before RX execution. 17,418 assertions; 1,922 cache and 1,114 wire mutations rejected by both. 180 matched P/R2 pairs (540 native launches); all matched wall/CPU medians slower. No continuous revocation, production credentials, remote service or physical validation.

- Added [R22-R1 authenticated cache writer](research/R22-R1.md) · [Reproduce](r22r/). 12,464-byte native authenticated cache writer; 4,672 assertions including 1,114 wire mutations, cache restoration, stage substitution, lost ACK, contention and process-kill recovery. 180 matched Q/R1 pairs (720 native launches); added cache durability slower in all four wall/CPU medians. Independent consumer freshness, remote service and physical durability remain open.

- Added [R22-Q authenticated anchor transport](research/R22-Q.md) · [Reproduce](r22q/). 8,368-byte native client and 12,472-byte authority worker; deployment-bound signed tickets and nonce-bound signed responses, atomic compare-and-advance and fresh-query recovery. 4,431 assertions; 865 malformed requests and 1,114 mutated responses rejected. 180 native socketpair transactions/360 launches, five-second deadline verified. Public test keys, no remote service or native cache integration yet.

- Added [R22-P independent lab anchor](research/R22-P.md) · [Reproduce](r22p/). 8,368-byte native manager and both consumers use a separately trusted authoritative anchor with cache recovery. 10,200 assertions including 2,229 mutated caches rejected by both consumers and 15 kill checkpoints; full cache restore rejected against unchanged anchor. 180 matched launches, four of six wall/CPU medians slower. Both-state restore still replayable; TPM unavailable.

- Added [R22-O signed transition counter](research/R22-O.md) · [Reproduce](r22o/). 8,368-byte native manager and two native consumers; signed monotonic transition ticket persisted atomically with the release. 16,436 assertions including 2,245 malformed records rejected in four contexts; stale/skip/overflow denied and explicit rollback advances sequence. All six wall/CPU medians slower in 180 matched launches. Full trusted-state restoration still permits replay; independent anchor remains open.

- Added [R22-M-ALT supplemental verification](research/R22-M-ALT.md). Independent R22-L-parent alternate, reconciled after canonical M/N. 15,091 exact active-state/status checks, including 2,304 envelope bit flips and 12,670 payload byte mutations through the lifecycle. 90 matched K/ALT pairs, 120 early-exit launches, ten stopped-child memory observations; ALT slower in every matched wall/CPU median. Canonical M/N and next roadmap unchanged.

- Added [R22-N persistent signed active envelope](research/R22-N.md) · [Reproduce](r22n/). 4,272-byte native manager retains the full 6,479-byte signed envelope; two 8,368-byte native consumers independently authenticate it. 12,493 assertions, including 3,058 malformed active cases rejected by each consumer. 180 matched lifecycle launches; update/rollback slower in both repeats. Test key and cooperative root only; replay protection remains open.

- Added [R22-M signed snapshot activation](research/R22-M.md) · [Reproduce](r22m/). 8,368-byte native signed lifecycle ELF, immutable signed source snapshot and staged payload comparison, 3,187 assertions including 1,525 mutation rejects. 180 matched launches; all six signed wall/CPU medians slower. Test keys and cooperative directory only; raw active format retained.

- Added [R22-L signed release manifests](research/R22-L.md) · [Reproduce](r22l/). 4,272-byte native ELF and 1,326-byte callable verifier. Both test releases passed. All 2,304 message/signature bit flips and 12,670 payload changes were rejected. Public test key only. Uses installed libsodium. Lifecycle integration remains open.

- Added [R22-K](research/R22-K.md): 3,894-byte native lifecycle ELF and 2,754-byte loader, inherited private dirfd, bounded component names, openat2 O_PATH before readable open, descriptor identity/owner/mode/link checks. 12,788 assertions including 12,670 operation-policy mutation rejects; root and inode replacement, stage negatives and syscall failure injection passed. 90 matched operation pairs; both update wall medians slightly slower, no overall speed claim. Foreign UID and socket inode fixtures blocked; cooperative private directory and trusted procfs only.

- Added [R22-J](research/R22-J.md): 3,029-byte native lifecycle manager, two exact pinned metadata versions and two consumer ELFs. 12,668 nonapproved mutations and 1,602 native lookup negatives rejected; 6 kill checkpoints, stage revalidation, 4 injected syscall failures, 60 actual activations with 456 exact concurrent-reader snapshots. 90 matched native/Python pairs; repeat 2 update 0.427 vs 20.110 ms including interpreter startup on tmpfs, not compiled-language or physical storage benchmark. Cooperative local directory, supplied rollback package; no signing/power-loss claim.

- Added [R22-I](research/R22-I.md): Native pinned external package loading: 965-byte scalar SHA-256, 1,736-byte loader, 3,422-byte external exchange ELF plus frozen 6,335-byte catalog. 196 hash oracle matches, 6,335 single-bit package substitutions rejected, ten re-pinned bad metadata rejects, RX write fault and forced mprotect failure cleanup, 36 valid transfers. 270 paired groups (540 launches); external executable 57.22% smaller but one-consumer total 21.98% larger, external wins 4/18 wall and 2/18 CPU medians. No signature or generic path sandbox.

- Added [R22-H](research/R22-H.md): A 6,335-byte immutable v1.0 network catalog integrates three exact frozen public components and five exports, with a 267-byte strict native resolver and 7,999-byte independent static exchange ELF. 815 native metadata/argument rejects, 18 offline integrity negatives, 20 independent resolved-engine checks, 36 native full exchanges; 270 timed launches and 15 live memory observations. Both public engines share one sealed 4 KiB SDK page; no shared user libraries. Prior regressions passed. Metadata-only resolver is not code authenticity or external package loader.

- Added [R22-G1](research/R22-G1.md): Selected 6,347-byte private 64 KiB send client; original public 4 KiB ABI unchanged. Two repeats of six-way comparison, 1,008 batches; 16 × 1 MiB repeat 2 wall 58.629 → 42.902 ms (26.83% lower), throughput 272.901 → 372.946 MiB/s (36.66% higher). All five large/mixed cells in both repeats beat frozen and R22-E; all 14 wall/CPU medians beat both C clients. Tiny-cell losses retained; ptrace profiling blocked; native interoperability and partial send/EAGAIN verified.

- Added [R22-G](research/R22-G.md): 975-byte public client progress engine, 6,347-byte native mux ELF and exact PZE1 receipt/EOF validation. 16 simultaneous 1 MiB native client-to-R22-F1 receiver transfers, 18 malformed receipt cases per build and independent stalled-peer isolation. 168 matched four-way groups, wins all 14 wall and CPU medians against both C clients; process-per-session large wall losses retained. Bounded preloaded stdin records, ordered result records, same wire as R22-E/F/F1.

- Preserved [R22-G-ALT](research/R22-G-ALT.md): Independent R22-F1-parent alternate, reconciled after canonical R22-G arrived. 983-byte engine and 6,355-byte ELF; 144 four-way groups and 96 direct canonical pairs. All 18 wall/CPU cells win against both matched C variants; process comparison mixed, no repeatable overall alternate win. Dedicated startup and actual healthy child FD closure evidence; canonical R22-G and next R22-G1 unchanged.

- Added [R22-F1](research/R22-F1.md): Selected 6,450-byte direct-byte receiver stages up to 4 KiB per session, then overlaps two independent FNV-1a chains; original public R22-F ABI unchanged. All eight wall and eight CPU median cells beat frozen R22-F, reuse, both C mux builds and R22-E processes in the six-way experiment; 16.90–27.13% wall reduction vs frozen, same full-session memory. Failed unroll/readiness reuse experiments retained. Public engine unchanged; private staged engine drains all spans before next network step.

- Added [R22-F](research/R22-F.md): 974-byte direct-machine-byte session engine, 6,192-byte standalone ELF, 16 concurrent maximum-size streams, independent deadlines and backpressure. 144 matched four-way groups; native mux wins all 12 wall/CPU median cells against both C mux builds, but some R22-E process comparison losses remain. Next R22-F1 large-stream optimization; preserve 4 KiB bounded progress. Exact wire compatibility, ordered distinct local records, no output durability claim.

- Added [R22-E](research/R22-E.md): independent direct-byte framed binary transfer up to 1 MiB, exact receiver output, validated receipt, 8 isolated concurrent sessions and cross-build interoperability. 240 matched three-way transaction groups: native wins all eight wall/CPU median cells vs dynamic and static C. Startup and process memory separately measured.

- Added [R22-D2](research/R22-D2.md): native versioned kernel vDSO resolver and standalone SDK bootstrap, RW then RX, actual child slot and bytes verified, fallback tested. 75 malformed rejects, 1,000 mutated-image trials, 60 native pairs, 720 timed launches; bound startup slightly slower. No host dynamic linker required by native fixtures.

- Added [R22-D1](research/R22-D1.md): direct-byte kernel-vDSO clock adapter, immutable optional load-time binding and raw syscall fallback; same ABI and deadline checks, 1,920 matched four-way groups, bound wins 8/8 median cells against original and C. Unbound losses retained; native standalone binder pending.

- Added [R22-D](research/R22-D.md): reusable 32-byte context and four versioned native calls, guarded buffer and independent native consumers, 960 matched direct-transaction pairs; all eight medians favor optimized C. Retain measured candidate and prior results.

- Preserved independent [R22-C-TCP](research/R22-C-TCP.md) strict versioned TCP alternate experiment: exact IPv4 peer policy, 2,775 final checks, 33 deadline cases, 2,048 timed child launches, retained repeat R22-B wins and no identity/authentication claim. Canonical R22-C Unix-stream work untouched.

- Added [R22-C](research/R22-C.md): direct-byte versioned client/server, strict framing and kernel UID/PID checks on inherited Unix streams, preserved prior TCP apps, 1,728 matched timed child launches and repeated equivalent C median wins. Abstract listener and actual cross-UID acceptance explicitly unverified.

- Added [R22-B](research/R22-B.md): native monotonic absolute one-second network transaction deadline, nonblocking TCP/poll, frozen R22-A wire, deadline and stop/resume tests, 2,048 matched timed child launches, all equivalent C median cells won. Retained original native overhead and unverified release gates.

- Added [R22-A](research/R22-A.md): direct-byte loopback TCP client/server, identical versioned prototype socket/span ABI, verified no external user-space shared library, independent protocol/negative and 598 direct-call checks, 1,024 timed child launches across separate dynamic and static C comparisons. R21-B power-cut gate remains open.

- Added [R21-C2](research/R21-C2.md): 1,834-byte static native storage apps, CRC32C loop unroll, byte-compatible R21-C format, 5,760 launches and two complete matched runs, original four losing cells reversed. Retained remaining static-C losses and QEMU setup blocker; added explicit local VM setup and [research checkpoint](RESEARCH-STATE.md).

- Added [R21-C](research/R21-C.md): five native versioned transactional storage apps, CAS, tombstones, history and immutable snapshots; 720 matched launches, 24 actual process-kill cases, 6 simulated errors and 24 modeled persistence cases. Added opt-in disposable QEMU power-cut runner (not executed in lab).

- Added [R21-B](research/R21-B.md): native atomic single-object commit/get/check/recover, contiguous frame writes, durable acknowledgement protocol, explicit uncertain status, crash checkpoint and native ABI tests, 512 matched launches; retain earlier candidate.

- Added [R21-A](research/R21-A.md): native framed-record I/O ABI, pack/unpack/verify, independent format oracle and 432 matched launches. Added [independent OS architecture direction](architecture/OS-DIRECTION.md), with no requirement to reproduce conventional OS architecture.

- Added [R20-C3](research/R20-C3.md): CPUID/XCR0-selected paired AVX2 shuffle classifier, portable fallbacks, opt-in 64 KiB reader, 2,282 checked final launches, 640 direct kernel timings and preserved intermediate experiments.

- Added [R20-C2](research/R20-C2.md): once-per-stream POPCNT selector with portable C1 fallback, native stream audit consumer, exhaustive and forced-fallback checks, scalar/optimized SIMD C baseline comparisons, 520 matched launches and 60 memory observations. Retained failed performance attempt and all prior artifacts.

- Added [R20-C1](research/R20-C1.md), direct SSE2 mask-based statistics component with portable SWAR counting, guarded scalar tails, exhaustive mask and byte tests, 180 matched launches, 96 component observations and 18 blocked-read memory snapshots. Original ABI and R20-B binaries retained; C comparison remains scalar.

- Added [R20-B](research/R20-B.md): independent CLI-only byte resolver, libc-only emitted ELF, unchanged R20-A payloads, runtime and SDK rejection tests, 144 matched launches.

- Added [R20-A](research/R20-A.md), shared streaming byte ABI, CRC-32 and statistics applications, independent oracle tests and matched C baseline.

- Added [R19-B](research/R19-B.md) with native active-view filtering, zero-delay clear, fixed-height process rows, and independent display, model and CPU measurements.

- Added [R19-A](research/R19.md) timing probes and eight live search windows under process turnover.

- Added the experimental [R18 Resources executable](r18/), native search event probes, paired CPU observations and [latency study](research/R18.md). R16 remains available.

- Added [R17](research/R17.md), two literal Linux ELF measurement helpers, rotated 40/128/256-worker benchmarks, application and Xvfb CPU, RSS/PSS, visible startup, process churn and search data. R13, R14 and R16 retain their original bytes.

- Added [R16](r16/) native UI invalidation: exact label/renderer/graph cache checks, visible Processor status updates, rate-graph scaling once per draw, direct one-second timer dispatch, 30 native fixture cases, live cadence/churn and production GUI checks. [Measured](research/R16.md) all six R16 windows below 1% in a 40-sleeper Xvfb lab, with mixed comparative CPU and fewer targeted setter calls. Original R13/R14 artifacts retained.

- Added [R15 native performance profiling](research/R15.md): sixteen direct-byte thread CPU scopes, five native clock calibration runs, two independent reproducible probe ELFs, 92 valid live intervals and 16 unchanged control windows across sparse and 40-sleeper workloads. Added raw CSVs, chart, GUI validation and screenshots. No production optimization or Ubuntu desktop performance claim.

- Added experimental [R14](r14/) with native timer cancellation, coalesced dispatch, on-demand search models, icon cache invalidation, a short procfs reader and [two paired series](research/R14.md). R13 remains available. The final series showed higher median CPU and startup latency.

- Added [R13](r13/), a direct-byte Resources build with one-time secondary page construction. [Paired results](research/R13.md) show a 444.79 ms median visible window and 2.937% median CPU. Included separate timing probes, layout checks and shortcut tests.

- Added [R12](r12/), a direct-byte Resources build with persistent GTK rows, change checks for metrics and progress bars, fewer sensor probes and deferred history initialization. [Six pairs](research/R12.md) show lower median CPU and slower median startup. R11 remains unchanged.

- Published [six paired Apps runs](benchmarks/r11-resources/) with Ubuntu Resources and R11 on Debian/Xvfb, including helper-aware RAM and CPU, window timings, ELF and library inventories, screenshots and raw samples.

- Redesigned [Resources](r11/README.md) around Apps and Processes with a split header, live sidebar, per-metric views, Ctrl+F and [refreshed measurements](research/R11.md). The earlier dashboard and timings remain in [the original revision](https://github.com/Anuppaul/Project-Zero/tree/8222fb3b4f12bed1c86f47a3cd70d4bde83f56e3/r11).

- Added [R11](r11/README.md), a native component library, desktop resources monitor, CLI report, extended byte resolver, SQLite snapshots, CSV export, [screenshots](r11/evidence/) and [resource measurements](research/R11.md).

- Published [R10](r10/README.md) with a direct-byte SDK, three applications, [Tally screenshot](r10/tally.png), malformed input checks and [paired measurements](research/R10.md).

- Added [R9](r9/README.md), the direct-byte PZ9A runtime and packer with raw and hex inputs, four standalone examples, [authoring instructions](r9/AUTHORING.md), integrity checks, screenshots and [research results](research/R9.md).

- Published [PZ-004](experiments/PZ-004.md) with a 24 KiB direct GTK application, native exporter, second board, local MCP adapter, update and repair checks, [R8 paper](research/R8.md), screenshots and C comparison.
- Preserved the [R7 dictionary lab](framework/dictionary/README.md) with its source lock and positive and negative measurements.

- Recorded [PZ3 on Ubuntu 26.04](experiments/PZ-003.md#ubuntu-2604-desktop) with a [desktop screenshot](experiments/screenshots/pz3-ubuntu-26.04.webp), 14 matching checksums and bilingual rendering. Separated the 32 KiB ELF from the 813 kB download and 4,974 kB additional dependency space. Added a verification diagram, expandable steps and an executable size chart to the README.

- Added [PZ3](pz3/README.md), a direct-byte GTK editor with three tabs, undo/redo, search and replacement, appearance controls and recoverable drafts. Replaced the prototype's native chooser with a focused path dialog. Added 20 [GUI checks](pz3/TESTS.md), screenshots and a reproducible hex image.

- Added the [R6-A.1 direct-byte CLI](framework/native/README.md), executable, flat hex image, SHA-256 manifest and 41 test results.

- Added the R6-A local MCP server, JSON fallback, config generator and byte round-trip tests. Desktop UI checks remain open.

- Archived R4-B through R5 original reproduction bundles, reports, raw CSVs, GUI evidence, cloud pilot and superseded R4-J run, with checksums. Preserved existing early-stage evidence.
- Paused new neural model training without canceling the research; adopted the R6 Universal Binary Generation Framework design.

- Added the [PZN1 binary-native tokenizer](benchmarks/native/README.md), reversible CLI, benchmark snapshots and restored calculator tests on 22 December 2026. PZ-002 used 1,761 static IDs or 1,248 copy IDs. Base64 transport of the packed copy stream used 2,468 o200k_base tokens.

- Published [R4-A offline counts](benchmarks/r4a/README.md) on 22 December 2026 with a [counter](benchmarks/r4a/count.py), [CSV snapshot](benchmarks/r4a/results.csv) and regression tests. PZ-002 editable hex used 4,711 o200k_base tokens against 1,949 for C source plus header.

- Published the [PZ-002 executable size comparison](experiments/PZ-002.md#executable-size-comparison) on 22 December 2026 with [C source](benchmarks/pz002-size/calculator.c), a [benchmark script](benchmarks/pz002-size/compare.sh) and [CSV results](benchmarks/pz002-size/results.csv). PZ-002 measured 6,144 bytes against 18,040 for standard C and 8,576 for the smallest tested C build. All five executables passed 430 terminal sequences each.

- Recorded the PZ-002 [Ubuntu 26.04 desktop test](experiments/PZ-002.md#ubuntu-2604-desktop-test) on 22 December 2026. The GTK window opened, all eight repository checksums matched and all 430 PZ-002 terminal sequences passed. [View screenshot](experiments/screenshots/pz-002-ubuntu-26.04.webp).

- Added [PZ-002](experiments/PZ-002.md) on 22 December 2026. The 6,144-byte calculator supports four arithmetic operations, decimals, sign changes, percent, backspace and clear. [Ubuntu CI](https://github.com/Anuppaul/Project-Zero/actions/runs/50986934735) passed 430 terminal sequences and GTK keypad and keyboard checks.

- Recorded the [PZ-001 Ubuntu 26.04 desktop test](experiments/PZ-001.md#ubuntu-2604-desktop-test) on 22 December 2026. The tester confirmed GUI operation, all four checksums matched and all 127 terminal cases passed. [View screenshot](experiments/screenshots/pz-001-ubuntu-26.04.webp).

- Implemented R3 automated paired trials with provider usage, correction logs, isolated GUI validation, resumable records and comparative reports. Live trials remain pending.

- Published the seven-stage roadmap, research design, prospective prompts and experiment record.
- Added a project logo, component license map, citation metadata and contribution guidance.
- Added byte reconstruction and verified copies in binary and machine-code. PZ-001 behavior is unchanged.

## Initial prototype · 8dbf887

- Introduced the GTK addition calculator, terminal mode, byte checks, GUI automation and paired trial reporter.
