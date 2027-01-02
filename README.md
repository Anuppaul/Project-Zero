<p align="center">
  <img src="brand/readme-logo.png" width="126" alt="Project Zero slashed zero">
</p>
<h1 align="center">Project Zero</h1>
<p align="center"><strong>Direct Binary Engineering System (DBES)</strong></p>
<p align="center">Software engineering directly in machine code.</p>
<p align="center">
  <a href="#development-progress">Progress</a> · <a href="#applications">Applications</a> · <a href="#run">Run locally</a> · <a href="#studies">Research map</a> · <a href="research/evidence/README.md">Evidence archive</a> · <a href="ROADMAP.md">Roadmap</a> · <a href="CITATION.cff">Cite</a>
</p>

**[OS target architecture and R31-O through R43 roadmap](os31/TARGET-ARCHITECTURE.md)** · Native service boundaries, desktop, recovery, hardware and self-hosting acceptance criteria.

**[R44-AF1 · Zero Browser v37](research/R44-AF1.md)** · The [ZNBEE architecture](research/ZNBEE.md) now has a DBES-linked integer function component. Two captured multipliers drive the [guest fare calculator](os44af1/metro-added.png). Full ECMAScript and Google results remain open. [Reproduce](os44af1/README.md)

**[R44-AE6 · Zero Browser v36](research/R44-AE6.md)** · The [guest](os44ae6/signal-departure.png) ran a 100,715-byte script with nested lexical blocks. Google displayed a [redirect notice](os44ae6/google-query.png). Full Google results remain open. [Reproduce](os44ae6/README.md)

**[R44-AE5 · Zero Browser v35](research/R44-AE5.md)** · Dynamic classic scripts update [CityPass](os44ae5/metro-added.png) in a private HTTPS trial. Google returned a [redirect notice](os44ae5/google-query.png) in both public trials. Full search results remain open. [Reproduce](os44ae5/README.md)

**[R44-AE4 · Zero Browser v34](research/R44-AE4.md)** · Script policy checks and a shared fare module drive the [private HTTPS test](os44ae4/quay-added.png). Google displayed a [redirect notice](os44ae4/google-query.png). Full search results remain open. [Reproduce](os44ae4/README.md)

**[R44-AE3 · Zero Browser v33](research/R44-AE3.md)** · Deferred scripts, microtasks and separate document events drive the [Riverline HTTPS test](os44ae3/pier-reserved.png). Google returned a [redirect notice](os44ae3/google-query.png) in passive mode. Google results remain open. [Reproduce](os44ae3/README.md)

**[R44-AE2 · Zero Browser v32](research/R44-AE2.md)** · Document globals, constructor prototypes and explicit exceptions drive a [ticket counter](os44ae2/atlas-updated.png) and its [error state](os44ae2/atlas-error.png). Google showed a [redirect notice](os44ae2/google-query.png). Search results remain open. [Reproduce](os44ae2/README.md)

**[R44-AE · Zero Browser v31](research/R44-AE.md)** · Array callbacks, for-of loops and template text drive an [interactive HTTPS test page](os44ae/tideway-available.png). Google returned a [JavaScript prompt](os44ae/google-query.png). Google results remain open. [Reproduce](os44ae/README.md)

**[R44-AD · Zero Browser v30](research/R44-AD.md)** · The guest displays Google’s [search form](os44ad/google-entry.png) in HTML mode. Google returned a [JavaScript prompt](os44ad/google-query.png). A separate Brave search reached [IANA](os44ad/follow-opened.png). [Reproduce](os44ad/README.md)

**[R44-AC · Zero Browser v29](research/R44-AC.md)** · Same-host page redirects, a saved Fetch response revalidated across reboot and a 1,049,600-byte streaming trial. Google failed to display on both tested addresses. [Reboot screen](os44ac/revalidated.png) · [Reproduce](os44ac/README.md)

**[R44-AB · Zero Browser v28](research/R44-AB.md)** · Buffered Fetch and XHR follow same-origin redirects and revalidate page-local responses. Seven Fetch calls produced five API requests, including a 304 with both validators. [Guest screen](os44ab/reuse.png) · [Reproduce](os44ab/README.md)

**[R44-AA · Zero Browser v27](research/R44-AA.md)** · Fetch and XHR now expose server status, reason phrases and selected headers. A page can read a 422 JSON reply, distinguish a 503 from a transport error and keep response metadata after reading the body. [Guest screen](os44aa/status.png) · [Reproduce](os44aa/README.md)

**[R44-Z · Zero Browser v26](research/R44-Z.md)** · Review longer form destinations, share files with a page before submission and receive changes through a retained FileList. XHR and Fetch support explicit cross-origin credentials on the tested HTTPS paths. [Guest screen](os44z/readlist.png) · [Reproduce](os44z/README.md)

**[R44-Y · Zero Browser v25](research/R44-Y.md)** · Native FileList snapshots, ArrayBuffer and Uint8Array views, all six XHR response type values and anonymous HTTPS CORS. The guest issued two preflights and sent only the authorized body. [Guest screen](os44y/preflight.png) · [Reproduce](os44y/README.md)

**[R44-X · Zero Browser v24](research/R44-X.md)** · JavaScript can assemble a File, preview a Blob slice and send it through XMLHttpRequest. The guest reported seven upload events before receiving the response. [Guest screen](os44x/sending.png) · [Reproduce](os44x/README.md)

**[R44-W · Zero Browser v23](research/R44-W.md)** · A web form can request a file through Zero OS Files. The guest sent a 98,307-byte file between text and hidden fields, displayed progress and sent a separate JavaScript FormData request. [Guest screen](os44w/progress.png) · [Reproduce](os44w/README.md)

**[R44-V · Zero Browser v22](research/R44-V.md)** · Files can send several selections in one HTTPS request. In the VM, the page handled a click during delivery and completed a second request before the upload reply. [Selection](os44v/selected.png) · [During upload](os44v/working.png) · [Reproduce](os44v/README.md)

**[R44-U · Zero Browser v21](research/R44-U.md)** · Zero OS Files now offers an explicit upload action. The guest cancelled without reading the selected file, then delivered all 65,539 bytes on confirmation. The browser supports 16 simultaneous HTTPS requests and 90,076 bytes per storage area. [Confirmation](os44u/permission.png) · [Result](os44u/delivered.png) · [Reproduce](os44u/README.md)

**[R44-T · Zero Browser v20](research/R44-T.md)** · A private HTTPS server received 14 concurrent requests and verified every byte of a 1 MiB POST in a separate test. Two persistent cookies and 18 localStorage keys survived a reboot. The guest imported v19 data and recovered an older valid profile after disk damage. [Upload screen](os44t/upload.png) · [Bounds and reproduction](os44t/README.md)

**[R44-S · Zero Browser v19](research/R44-S.md)** · Eight HTTPS requests reached a test server before it released any response. The guest reclaimed all 768 network pages, sent JSON and form POSTs, and recovered a saved destination after the newest disk record was damaged. [Guest screen](os44s/booking.png) · [Limits and reproduction](os44s/README.md)

**[R44-R · Zero Browser v18](research/R44-R.md)** · Two HTTPS transfers can overlap under one network grant. The guest displayed 1,024 bytes from a paused stream, read a second response with async/await, and painted the fare from nested JSON. The stream finished at 263,168 bytes. [During transfer](os44r/partial.png) · [After transfer](os44r/finished.png) · [Run and limits](os44r/README.md)

**[R44-Q · Zero Browser v17](research/R44-Q.md)** · The browser queues promise reactions, timers and same-origin GETs. In QEMU, a timer repainted the page while a test origin withheld its response. The signed interpreter matched Chromium on 70 asynchronous examples. [Guest capture](os44q/timetable.png) · [Reproduce the tests](os44q/README.md)

**[R44-P · Zero Browser v16](research/R44-P.md)** · The browser supports live DOM collections, selector chains and click and input propagation. Twelve QEMU runs with vTPM 2.0 passed. Chromium matched 224 script results, 38 event traces and 288 text colors in host comparisons. [Guest capture](os44p/budget.png) · [Reproduce the tests](os44p/README.md)

**[R44-O · Zero Browser v15](research/R44-O.md)** · The guest releases unused heap pages during collection. Scoped selectors and static node lists share the 2,048-record heap. The native interpreter matched Chromium in 120 script comparisons. Full HTML5 compatibility remains open. [Guest capture](os44o/budget.png) · [Reproduce the tests](os44o/README.md)

**[R44-N · Zero Browser v14](research/R44-N.md)** · A signed QEMU boundary build runs on page 78. The document heap grows from zero to 1,024 records on demand. HTML tree recovery and DOM access improved. Full HTML5 compatibility remains open. [Guest capture](os44n/budget.png) · [Reproduce the tests](os44n/README.md)

**[R44-M · Zero Browser v13](research/R44-M.md)** · A signed boundary build executed on page 41 in QEMU with a vTPM. The browser now tracks parent, child and sibling links, collects unreachable cycles and compacts strings. [Guest capture](os44m/budget.png) · [Reproduction and limits](os44m/README.md)

**[R44-L · Zero Browser v12](research/R44-L.md)** · The signed release contains 67,389 bytes of application code and constants before alignment. A QEMU test executed a branch in the last five bytes of a 92 KiB mapping. The guest built route cards from nested records and mixed arrays. [Screenshot](os44l/budget.png) · [Reproduction and limits](os44l/README.md)

**[R44-K · Zero Browser v11](research/R44-K.md)** · The guest passed an object and an array to a price function, updated text and changed a CSS class on click. The live CERN project page now uses 24 scroll rows instead of 48 with all 58 paint commands. [Interactive test](os44k/budget.png) · [CERN](os44k/project.png) · [Run and limits](os44k/README.md)

**[R44-J · Zero Browser v10](research/R44-J.md)** · In QEMU with a vTPM, the signed browser followed a CERN link over managed HTTPS and restored the scroll position after Back and Forward. A private site exercised named functions, loops and three DOM events. [Live page](os44j/project.png) · [Typing](os44j/typed.png) · [Run and limits](os44j/README.md)

**[R44-I · Zero Browser v9](research/R44-I.md)** · In QEMU with a vTPM, the browser edited text, ran button scripts, followed same-origin links and submitted GET forms on a private HTTPS site. The signed release separately rendered CERN and searched Brave through managed HTTPS. [Guest screenshot](os44i/preview.png) · [Run and limits](os44i/README.md)

**[R44-H · Zero Browser v8](research/R44-H.md)** · The VM laid out the complete CERN home page through managed HTTPS. A private HTTPS test site exercised external CSS, PNG, JPEG, WebP and a JavaScript subset. A separate 1 MiB document scrolled to its final heading. [Run it](os44h/README.md) · [CERN](os44h/cern.png) · [Atlas](os44h/atlas.png) · [End](os44h/stream.png)

**[R44-G · TLS 1.3 and larger web responses](research/R44-G.md)** · The guest read a 1,086,144-byte Wikipedia body via managed HTTPS. A direct private HTTPS origin exercised CSS grid, Bengali text and an embedded PNG. ISRG Root X1 verified two public intermediate certificates in a separate VM test. Direct public-site authentication remains unverified. [Run it](os44g/README.md) · [Atlas](os44g/atlas.png) · [Wikipedia](os44g/wiki.png)

**[R44-F · Live HTTPS search in Zero Browser](research/R44-F.md)** · In QEMU with a vTPM, the signed guest searched Brave for saturn and followed a result to NASA. The guest validates the managed proxy certificate and displays a bounded text view. Direct public Web PKI remains open. [Run it](os44f/README.md) · [Search](os44f/search.png) · [NASA](os44f/nasa.png)

**[R44-E · URL entry and search on a test origin](research/R44-E.md)** · The signed browser can request a page, search a three-entry test catalog and follow results over guest TCP. Layout adds more grid and flex options. Baseline JPEG and lossless WebP run inside the browser. Public Internet browsing and full CSS support remain open. [Run it](os44e/README.md) · [Search](os44e/search.png) · [Images](os44e/gallery.png)

**[R44-D · CSS and embedded images in Zero Browser](research/R44-D.md)** · The signed browser now lays out local English and Bengali HTML, applies a CSS subset and decodes PNG and BMP images. QEMU and vTPM 2.0 tests exercised column reflow, alpha blending, file revocation and cold boot. [Run it](os44d/README.md) · [Guest screenshot](os44d/compact.png) · [বাংলা](os44d/bengali.png)

**[R44-C · Zero Browser gets tabs and a local address bar](research/R44-C.md)** · Read English and Bengali pages in an 11-row window. Switch between three tabs, follow links and scroll by keyboard or USB mouse. The QEMU and vTPM 2.0 checks cover file access, revocation and cold boot. [Run it](os44c/README.md) · [Guest screenshot](os44c/browser.png) · [বাংলা](os44c/bengali.png)

**[R44-B · Open a local file in Zero Browser](research/R44-B.md)** · Select one HTML file in Files and grant read access to the running browser. In QEMU with a vTPM 2.0, the browser streamed a 1 MiB document with 37,448 lines, handled revocation and recovered from a damaged primary copy. Each new 32 KiB window still requires a full-file integrity check. [Run it](os44b/README.md) · [Guest screenshot](os44b/browser.png)

**[R44-A · Zero Browser opens signed local HTML](research/R44-A.md)** · The first Zero Browser package runs as an isolated Ring 3 app on R43-U. It displays English and Bengali text, follows local links, scrolls and restores navigation history. The QEMU Secure Boot and vTPM test compared 133 rendered controls and relaunched the installed app after a cold boot. [Run the reader](os44a/README.md) · [Bengali screen](os44a/bangla.png)

**[R43-Q through R43-U · Storage expansion and interrupted rebuilds](research/R43-U.md)** · Files ran 96 simultaneous operations in the two-controller test. In a separate six-controller VM, two extra mirrored pairs expanded the volume. The guest kept files readable after one expansion member left and recovered a replacement across a power cut. [Reproduce the tests](os43u/README.md).

**[R43-P · More file workers, automatic rebuild and disk expansion](research/R43-P.md)** · Files can run 63 background operations alongside one interactive operation. A returning controller can rebuild automatically in a managed bay. The running guest can enroll one extra mirrored NVMe pair and use the added pages without repartitioning. [Try the Q35 lab](os43p/README.md).

**[Zero Browser component sharing study](research/Shared-Native-Components.md)** · A two-app QEMU frame audit distinguishes one resident control painter from private copies of the GUI client. It explains when sharing would save RAM and which browser features still need implementation.

**[R43-O · Automatic primary failover in Files](research/R43-O.md)** · The running desktop kept serving files from the mirror after a primary NVMe removal, read error or failed flush in the managed Q35 profile. Returning media require an explicit verified rebuild. [Run the lab](os43o/README.md) to exercise 32 concurrent file operations and automatic quota changes within the signed volume.

**[R43-N · Live NVMe replacement and recovery](research/R43-N.md)** · Files kept accepting writes on the primary during a managed mirror swap. The guest rebuilt a blank spare and recovered a stale mirror on restart. Separate tests held 16 file operations in flight and repaired the last of 41 file extents. [Try it](os43n/README.md) · [Desktop capture](os43n/rebuilt.png) · [VM results](os43n/verified.log) · [Replacement trace](os43n/replacement.log).

**[R43-M · Eight file jobs across two NVMe controllers](research/R43-M.md)** · Files now assigns workers on demand and uses gaps between existing files. Eight resizes advanced while Search accepted input. A cold boot recovered all eight sizes. [Try it](os43m/README.md) · [Desktop capture](os43m/eight.png) · [VM results](os43m/verified.log) · [Fragment recovery](os43m/fragment.log).

**[R43-L · 64-bit files and two concurrent jobs](research/R43-L.md)** · Files can copy or resize two files while you use the desktop. QEMU held a read and a write on separate NVMe queues and completed the read first. A cold boot recovered edits beyond 4 GiB and at the last byte of a maximum-length sparse file. [Try it](os43l/README.md) · [VM results](os43l/verified.log) · [Queue evidence](os43l/queues.log) · [Desktop capture](os43l/parallel.png).

**[R43-K · Use the desktop during file operations](research/R43-K.md)** · Files now streams past 64 MiB in the background. A 128 MiB + 1 byte file survived a cold boot. Search and app input worked during a large resize. Search also responded during a stalled NVMe read. [Run it](os43k/README.md) · [61 QEMU sessions](os43k/verified.log) · [Input timing](os43k/latency.log) · [Progress view](os43k/background.png).

**[R43-J · Mount user storage from Files](research/R43-J.md)** · Press F9, then V to mount the paired volume on the running desktop. The native file manager can edit files up to 64 MiB, commit changes through the TPM and repair damaged copies. [Run the desktop](os43j/README.md) · [47 verified QEMU sessions](os43j/verified.log) · [Power cuts](os43j/power.log) · [Screen capture](os43j/middle.png).

**[R43-I · Expand and recover user storage](research/R43-I.md)** · The signed guest adds a third partition, allocates file extents on demand and commits a mirrored directory through TPM 2.0. A recovery drill restored the live files and the desktop after the entire user partition and both desktop slots were erased. [Run the owner commands](os43i/README.md) · [Verified sessions](os43i/verified.log) · [Recovery evidence](os43i/loss.log).

**[R43-H · Recover onto a larger NVMe disk](research/R43-H.md)** · A 64 MiB archive restored Zero OS onto nine tested disk sizes through 8 GiB plus one sector. The guest binds the exact capacity to a TPM grant, builds both GPT headers and leaves spare space unallocated. [Repeat the test](os43h/README.md) · [VM checks](os43h/verified.log) · [Largest run](os43h/eight.log).

**[R43-G · Replace a lost OS disk](research/R43-G.md)** · A signed recovery image and a single-use TPM grant provision a blank NVMe namespace from a paired archive. The Q35 guest recovered across 11 consecutive interrupted writes and cold-booted without the two recovery drives. [Repeat the drill](os43g/README.md) · [Power cuts](os43g/power.log) · [TPM transitions](os43g/boundary.log).

**[R43-F · Recover both GPT copies](research/R43-F.md)** · The signed recovery image restores the paired disk’s partition tables and verifies both CRCs per copy. A final flush also preserves firmware repairs during an abrupt VM exit. [Recovery drill](os43f/README.md) · [Before](os43f/before.log) · [After](os43f/after.log).

**[R43-E · Recover the signed EFI boot path](research/R43-E.md)** · A separate read-only rescue disk can restore the dedicated EFI partition and the TPM-bound OS bank. In QEMU the desktop then cold-booted with both recovery disks detached. [Run the recovery drill](os43e/README.md) · [Power cuts and I/O failures](os43e/power.log).

**[R43-D · Native ATA retry and endurance testing](research/R43-D.md)** · The PC catalog uses elapsed time for disk waits. A busy release channel preserves the first timeout on retry. QEMU TCG with vTPM 2.0 passed the storage, power-cut and short desktop tests. [Run the lab](os43d/README.md) · [24-hour KVM harness and open qualification](os43d/QUALIFICATION.md).

**[R43-C · Boot recovery under storage latency](research/R43-C.md)** · The native PC driver now measures elapsed time while waiting for both ATA drives. QEMU with vTPM 2.0 verified delayed flushes, cold repair and interrupted publication. [Run the desktop and tests](os43c/README.md).

**[R43-B · QEMU vTPM 2.0](research/R43-B.md)** · The firmware counter passed cold boots with TIS and CRB. A signed manager enforced rotation and revocation across two interrupted transactions. The R43 desktop also exercised the same socket transport. QEMU used TCG. KVM and physical qualification remain unverified. [Reproduce](os43b/README.md).

**[R43 recovery and hardware qualification](research/R43.md)** · The VM restored the TPM-committed OS from a paired drive, including a Secure Boot run from separate read-only media. The hardware probe and short stress tests ran in QEMU. Physical qualification, extended endurance and production release approval remain open. [Run the tests](os43/README.md) · [Probe screen](os43/pc.png).

**[R42 self-hosted DBES](research/R42.md)** · Zero OS built, verified, installed and booted two successive native desktops in the same VM. The first successor built the second. The tests covered 1, 2, 4 and 8 vCPUs, interrupted installs and disk replay. [Build a successor](os42/README.md) · [Verified preview](os42/preview2.png).

**[R41 native 2D display](research/R41.md)** · The resident issues SVGA II fills and copies, switches between 1× and 2× and recovers on the CPU. VM tests verified identical pixels after a compositor restart and denied app control of the GPU. [Restored desktop](os41/resumed.png) · [Run the lab](os41/README.md).

**[R40 native application ecosystem](research/R40.md)** · Install signed packages from NVMe, launch them side by side, update, revoke and remove them in the desktop. A new publisher joined after the guest image was built. VM tests checked admission, recovery and the TPM-backed version floor. [Two live apps](os40/running.png) · [Try Packages](os40/README.md).

**[R39 native networking](research/R39.md)** · Goals exchanged Bengali text with OpenSSL over authenticated DTLS. Notes remained denied. The VM verified grant withdrawal, controller reset, offline editing and reconnection. [VM screenshot](os39/connected.png) · [Run the desktop](os39/README.md).

**[R38 native drivers](research/R38.md)** · USB keyboard and mouse input, AC’97 playback and capture, and NVMe draft storage passed the QEMU profile. The tests verified 202 full frames, device reattachment, controller reset, audio samples and cold-boot data. [VM screenshot](os38/action.png) · [Run the desktop](os38/README.md).

**[R37 native desktop](research/R37.md)** · The launcher, taskbar, file manager, search and notifications run together. QEMU verified 425 full frames, including Bengali input isolation, compositor recovery and cold-boot file persistence. [Desktop capture](os37/desktop.png) · [Run the VM](os37/README.md).

**[R36 native GUI SDK](research/R36.md)** · Notes and Goals use a shared set of eight controls, timer-driven animation and English/Bengali editing. QEMU verified 334 full frames across 1, 2, 4 and 8 vCPUs. [VM display](os36/recovery.png) · [SDK and reproduction](os36/README.md).

**[R35 native compositor](research/R35.md)** · Signed apps now own independent windows. The CPU compositor passed 76 pixel comparisons on 1, 2, 4 and 8 vCPUs, including focus changes and recovery. The archive records 23 successful boots and one catalog failure that did not recur in three fresh repeats. [VM screen](os35/tab.png) · [Reproduction](os35/README.md).

**[R34 live CPU migration](research/R34.md)** · 48 VM boots passed. The resident balances 16 slots across up to eight vCPUs and preserves x87, MXCSR and all 16 XMM registers when applications move. Signed apps verified CPU changes and clean slot reuse. [Reproduction](os34/README.md).

**[R33-G native SMP](research/R33-G.md)** · 44 VM boots passed across 1, 2, 4 and 8 vCPUs. CPU-local scheduling ran 14 signed applications alongside two pinned services. Concurrent heap requests, timer preemption, cross-CPU mapping checks, live key revocation and enrolled Q35 were verified. The v6 media format is unchanged. [Reproduction](os33g/README.md).

**[R33-F dynamic application memory](research/R33-F.md)** · The native allocator now supplies page tables, stacks, code, data and private heaps on demand. The scheduler supports 14 concurrent Ring 3 applications alongside two pinned services. Signed executable capacity increased to 64 KiB. The single-CPU VM suite passed 45 R33-F boots, 39 R33-E regression boots and 12 forced-stop recoveries across both versions. Closing all 14 apps returned all 437 allocated frames. [Verification log](os33f/repro.log). Version 6 requires fresh media and signed re-import.

**[R33-E runtime scaling and TPM-backed catalog recovery](research/R33-E.md)** · Two pinned services plus up to six concurrent Ring 3 applications, four RX pages per app, and native TPM 2.0 TIS disk freshness checks. The VM suite completed 39 boots including enrolled Q35, recovered from six forced stops and passed 18 R33-D regression boots. The TPM protects application catalog history and package selection on the qualified VM. Physical provisioning and full release-chain qualification remain open.

**[R33-D dynamic catalog and segmented loader](research/R33-D.md)** · Native named package import, 32 catalog rows, 8 KiB RX plus RO/NX and RW/NX segments, signing-key rotation and live revocation. Verified in 18 lifecycle boots, two additional same-image discovery boots, four interrupted revocations, enrolled Q35 and an R33-C regression. Two runtime slots and eight key positions. Independent rollback protection remains open.

**[R33-C native persistent application registry](research/R33-C.md)** · Two signed persistent identities with 4,096-byte executable admission, transactional install/update/uninstall, retained version floor and generation-bound permission lifecycle. 16 lifecycle boots, one live-upgrade VM, five actual crash/recovery cases and R33-B2 regression passed. Bounded profile verified; extensible catalog, multi-page loader and R31-O production trust remain open.

**[R33-B2 native dynamic application pool](research/R33-B2.md)** · Two independently signed runtime applications plus two boot services, native first-free allocation, generation-bound authority, independent fault restart/quarantine and exact seven-page reclamation. Twelve PC profiles, enrolled Q35 and three predecessor regressions passed. Bounded four-slot pool verified; persistent package authority and R31-O trust remain open.

**[R33-B1 independently signed applications](research/R33-B1.md)** · Native RSA-2048/SHA-256 authentication of deferred manifests, separate identity/version/SDK-rights policy, runtime close/relaunch and signed fault recovery. Fifteen PC profiles, one enrolled Q35 and three R33-A regressions passed. Single deferred slot verified; multi-slot allocation, package authority lifecycle and R31-O trust remain open.

**[R33-A native runtime admission](research/R33-A.md)** · Deferred package launched after readiness through authenticated manager rights, exact-generation close and relaunch, isolated fault restart, no-launch and missing/altered refusal. Eight PC profiles, signed Q35 direct resident, two R32-C regressions passed. Fixed pinned-package profile verified; independently signed arbitrary app admission/dynamic slot allocation and R31-O trust remain open.

**[R32-C isolated recovery policy](research/R32-C.md)** · Native Ring 3 supervisor decides restart or quarantine through authenticated generation-bound capability records. Wrong rights, foreign objects, stale/duplicate decisions and excessive retry requests refused; missing/faulted/stalled policy fails closed. Ten PC cases, one enrolled Q35 signed direct-resident case and two R32-B regressions passed. Fixed-profile R32 lab criteria verified; dynamic capability allocation, R33 and R31-O production trust remain open.

**[R32-B persistent service recovery](research/R32-B.md)** · Native post-ready Ring 3 time slices, selected-slot fault cleanup and restart, stale grant denial, bounded quarantine and continuing SDK workers. Seven PC cases, two extended profiles, an enrolled signed Q35 direct-resident case and four R32-A regression cases passed. Bounded R32-B profile verified; broader isolated restart-policy, dynamic applications and R31-O trust remain open.

**[R32-A service recovery checkpoint](research/R32-A.md)** · Actual PC/OVMF Ring 3 fault and one restart, stale generation denial, exact reclamation, prior SDK receipts and live resident UART; two positive and two fail-closed VM cases. Full R32 and R31-O remain open; no gate promotion.

**[R31-O-C counter transactions](research/R31-O-C.md)** · 14 Q35 VM cases passed, including two interrupted policy transitions. The positive path used a disposable libtpms engine over a test-only COM2 adapter. The later [R43-B study](research/R43-B.md) exercised firmware TCG2. Authenticated platform enrollment remains open.

**Latest completed bounded OS milestone** · [R31-N native release signing and key lifecycle](research/R31-N.md) · [Signed release media and tests](os31n/) · [11/12 full OS gates; final VM release verified](os31/ARCHITECTURE.md)

**Earlier R31-O-B verification checkpoint** · [R31-O-B](research/R31-O-B.md) resolves the Q35 native PCI secondary IDE timing admission failure: both newly built and custom-key Secure Boot signed resident versions pass the full live SDK oracle; nine signed release transactions, absent/ambiguous negative topologies and legacy PC regression pass. [R43-B](research/R43-B.md) subsequently verified a guest vTPM and interrupted policy changes. Provisioning and deployment trust remain open. No change to the full OS gate count. [Code and tests](os31o/).

[R28-CS reparented desktop window selection](research/R28-CS.md): Owner R28-CR multiple-title failure. New external selector requires native window properties and one ancestor chain; unrelated matches refused. Real authenticated private Xorg normal and same-title reparented summary/profile both pass existing exact native origin verification. Actual Ubuntu rerun pending, no native change or owner/production promotion.

[R28-CR automated target desktop qualification](research/R28-CR.md): External Xlib/XTEST automation of both unchanged native session modes, exact export rows and native origin recheck; actual private authenticated Xorg both modes passed. Guarded window-target input; actual owner-target automated result pending, no human witness or production promotion.

[R28-CQ selected Xauthority empty-display compatibility](research/R28-CQ.md): Owner-reported eight sealed native images passed but selected MIT records had empty display-number suffixes. Actual generated xauth authority reproduces both records and frozen refusal; corrected external launcher admits selected empty-number records and exact matching explicit records only with one unique normalized cookie, refuses ambiguity/wrong display/malformed input. Native authentication, binary identities and owner/reviewer protocol unchanged; no physical acceptance or gate promotion, strict exit 3.

[R28-CP exact exported-row desktop rehearsal](research/R28-CP.md): External summary-only diagnostic using frozen native bundle publisher and inspector; exact exported rows, missing/extra/order/value mismatches and stable private packet path. Two actual native-publisher runs with simulated X11 peer (exact Shift+Enter sequence and prior aggregate mismatch pattern), seven native-validated row diagnostics, six malformed/corrupt refusals, blocked missing DISPLAY. No new runtime, physical witness or gate promotion; strict production exit 3.

[R28-CO final bounded native-chain qualification and acceptance matrix](research/R28-CO.md): No new runtime; independent external orchestration of 14 frozen CA..CN suites in fresh isolated fixtures, 528 fresh case groups (including synthetic/refusal and external decoder cases, not additive acceptance count), per-suite semantic audits and cross-output identity, 1,050 deduplicated source hashes, 25 exact static literal ELF/hex pairs, 94 baseline GitHub file pins. Historical 2,993 baseline and all 27 inherited gate dispositions unchanged; BV and CN strict exits3, 14 matrix mutation refusals. Historical optional 29-package/47-edge/973-file evidence retained, no new OSV query or managed change. Current cloud AF_UNIX bind EPERM, no display or KVM device; no physical owner or independent review. Production NOT_ACCEPTED; next feasible gate work is external owner-authorized target and independent production trust/review.

[R28-CN direct-machine-code consolidated native compatibility bootstrap and owner handoff](research/R28-CN.md): 136,509-byte static bootstrap bundles three exact CM control binaries, references four embedded runtime pins, isolated no-replace control installation/verify/resync, dual-directory independent leases and exact active/disabled compatibility handoff (384-byte binary observation). 51 actual native qualification groups + four external decoder refusal groups: installed control-plane build/inspect/confirm/state/recovery, actual root crash and runtime lease contention, real release marker refusal and owner quarantine, old/mixed/tampered member refusal, rollback handoff, actual partial write signal, pre/postcommit sync/rename faults and exact resync. Frozen components and authority unchanged. Owner rehearsal documented; unsigned point-in-time record does not attest owner/production/physical readiness. Strict external acceptance exit3.

[R28-CM direct-machine-code active release dispatch and lifetime protection](research/R28-CM.md): 66,152-byte active dispatcher, 62,486-byte marker-aware release manager, 1,656-byte owner release-intent quarantine. Exact four-member active tree under independent parent lease, selected installed readback sealed memfd, fixed selectors, verified subreaper ECHILD drain; separate persistent release intent before fork, marked manager/dispatcher block after crash. 41 actual groups including actual installed native four-tool execution, live sealed nested chain transition refusal, inner root crash/drain, actual dispatcher SIGKILL with released lock and retained intent, exact owner recovery, marker sync/unlink failures and site-specific post-unlink exit68, preserved final/unknown exit. Frozen payloads and authority unchanged. Cooperative CM family only; old CL/direct launch bypass, physical power-loss and production acceptance not qualified.

[R28-CL direct-machine-code consolidated marked native release candidate](research/R28-CL.md): 62,400-byte self-contained literal manager embeds four exact marked-family binaries (57,467 bytes), no lab-only orphan executable or external installer runtime. Disabled-first installation, independent parent lease, exact four-member verification, no-replace activate/rollback, owner-acknowledged resync. 45 actual isolated groups: installed four-tool build/inspect/confirm/state/quarantine/recovery, exact reactivation and unchanged authority, mixed-version/tamper refusal, actual partial write SIGXFSZ, precommit sync/rename failure and three postcommit parent-sync uncertainty/resync cases. Rollback to disabled retains original inode/bytes, not user data rollback or process termination. Digest-pinned unsigned candidate, direct launch not mediated, no physical power-loss or production acceptance.

[R28-CK direct-machine-code persistent recovery-state reconciliation](research/R28-CK.md): 6,795-byte literal native reporter independently locks the owner directory and samples seven exact nofollow names twice; optional owner-acknowledged directory fsync, 624-byte binary report, no tracked-file mutations. 36 actual isolated groups including actual live marked lease contention, real frozen root crash/stale capture recovery, actual prelaunch intent uncertainty and owner recovery, exact site-specific second-sample disagreement, and actual CJ exit56 via post-unlink fsync-only EIO. Final preserved and verified; after directory resync original exit remains unknown (8) and retry collision preserves final (24). Metadata-only observation, no process-liveness, content-integrity, power-loss or production claim; frozen predecessor bytes and authority unchanged.

[R28-CJ direct-machine-code persistent crash-intent admission](research/R28-CJ.md): 44,506-byte marked lifecycle guardian, 4,543-byte separate lab guardian, 1,849-byte marked quarantine and 4,317-byte marked confirm. Exclusive 128-byte owner marker synced before fork; only clean ECHILD drain can retire it. 28 actual groups including actual real and lab guardian SIGKILL, released kernel lease with surviving marker, live adopted lab orphan, fail-closed marked writer/recovery/confirm, exact owner-quarantine and retry, three injected marker-related faults and malformed-name refusal. Frozen predecessor bytes and authority unchanged. Marked family only; owner independently verifies quiescence, no physical power-loss or production claim.

[R28-CI direct-machine-code native crash-lifetime lease guardian](research/R28-CI.md): New 43,411-byte literal native lifecycle guardian embeds exact CF runner; separate 3,508-byte lab guardian and 453-byte orphan stimulus. Independent OFD lease, verified child subreaper, fixed sealed exec, 20s observed direct-root deadline, wait4(-1) adopted-child drain until ECHILD while retaining lease. 28 actual groups: 16 genuine guarded publications, admission/lease/subreaper refusals, injected postcommit forwarding, real frozen writer SIGKILL while nested components live then exact recovery; three actual isolated lab orphan cases (crash50/deadline51/normal-root-with-adoption52) with live reparent/lease contention, reaping and exact retries. Guardian loss/host failure, uncooperative descendants, indefinite drain availability and production acceptance remain unqualified. Frozen components unchanged, fresh/strict replay.

[R28-CH direct-machine-code cooperative writer/recovery lease](research/R28-CH.md): Three separate literal native leased variants: 40,291-byte integrated writer, 1,508-byte quarantine, 4,220-byte confirmation. Independently open admitted directory inode via openat dot, verify identity, exclusive nonblocking flock held through process exit; shared caller OFD cannot bypass; busy40/error41 before mutation. 21 actual isolated groups: same-OFD refusal for all three, same-inode alias, independent directory, actual live writer vs writer/quarantine/confirmation, actual paused confirmation vs writer with normal/SIGKILL release, targeted flock faults and archive recovery. Frozen components unchanged, actual /proc FLOCK readbacks, exact authority and fresh/strict replay. Advisory cooperative scope only; no writer-parent crash descendant guarantee or production acceptance.

[R28-CG direct-machine-code owner-controlled stale receipt recovery](research/R28-CG.md): New 1,255-byte literal native quarantine and 3,967-byte final confirmation executables; explicit owner-quiescent acknowledgment, FD0/read-only inode and FD3 private directory binding, fixed no-replace archive names, file/directory fsync, final same-buffer resync with known-exit 0 versus unknown-exit 8 (unbound). 39 actual isolated groups including narrow test-only seccomp EIO on integrated publisher directory fsync (exit26 success/negative receipts), actual capture unlink EIO (exit34), frozen publisher SIGXFSZ 100-byte stage, preserved quarantine and exact retries, resync/identity/collision refusals. Frozen components unchanged, fresh/strict replay, no live-writer enforcement, hardware power-loss or production acceptance.

[R28-CF direct-machine-code integrated supervised receipt publication](research/R28-CF.md): New 40,070-byte literal static x86-64 integrated runner embeds exact CB supervisor and CE publisher with sealed byte rereads. Fixed selector, explicit authority/destination FDs, private named capture, owned-child wait4 derives actual exit 0/10/11, capture identity/unlink, exact CE exec and atomic publication; 8-second outer deadline per phase. 36 actual isolated groups: 16 genuine verified publications including four exact recoveries, seven admission, six collision, one FSIZE setup refusal, two actual supervisor interventions, four concurrent races. Actual sealed component readbacks, unchanged authority and fresh/strict replays. No caller exit claim, publisher timeout/postcommit uncertainty, power-loss, full-tree, physical or production acceptance.

[R28-CE direct-machine-code native atomic receipt publication](research/R28-CE.md): New 3,990-byte literal static x86-64 atomic receipt publisher; exact pinned CC verifier flow followed by publication of the same verified buffer using explicit owner-private FD3, exclusive mode-0600 stage, file fsync, exact reread, stage identity, renameat2 NOREPLACE and directory fsync. 39 actual isolated case groups: seven genuine receipts, seven collisions, 12 malformed/mismatched, four destination refusals, three kernel FSIZE failure/cleanup recoveries, six concurrent races with one exact winner. Frozen CC accepts genuine published bytes; authority unchanged, fresh/strict replay. No power-loss, postcommit fsync failure, uncertain cleanup, hostile same-UID containment or production acceptance.

[R28-CD actual native supervisor failure-path qualification](research/R28-CD.md): New 2,086-byte literal fixed lab worker and 6,716-byte pinned CB supervisor derivative, distinct PZRSLAB1 magic. Eleven actual isolated stimuli: CPU soft SIGXCPU and hard SIGKILL with sealed-image/limit readback, five raw-zero invalid-output branches, success, late reap, wall kill, and partial delivery exit 14. Eleven exact frozen 1 MiB rebuild/80-byte inspect recoveries with native CC acceptance, eleven lab receipt/frame refusals by native CC, unchanged authority and fresh/strict replay. Fault stimuli and externally induced stop/FSIZE cases qualify the lab derivative, not forced branches in frozen production supervisor. No exact CPU-time bound, whole-tree, physical or production acceptance.

[R28-CC direct-machine-code independent native outcome receipt verifier](research/R28-CC.md): New 2,936-byte literal static x86-64 independent PZRSUP01 receipt verifier; bounded regular-file pread, exact framing, frozen guard pin, shared pinned SHA primitive, strict terminal wait-status grammar and all four outcome invariants bound to caller-observed selector/exit. 112 actual native verifier invocations: 16 genuine supervisor receipts, 32 actual-receipt mismatch refusals, 16 valid synthetic branches, 43 malformed synthetic refusals, five admission refusals. Four exact rebuild/inspect recoveries, unchanged authority, fresh replay, strict exit 3. Synthetic outcome 3 and late-reap semantics do not qualify actual supervisor branches. No receipt authenticity or production acceptance.

[R28-CB direct-machine-code bounded native resource supervisor](research/R28-CB.md): New 32,431-byte literal static x86-64 supervisor embeds exact 27,980-byte guard; direct owned-child fork/execveat, monotonic deadline, process-group SIGKILL and wait4, sealed output spools and bounded PZRSUP01 outcome receipt. 22 actual case groups, eight invalid receipt refusals, four exact 1 MiB rebuild/inspect recoveries, independent blocked delegate observation and reaping, unchanged authority, fresh replay and strict exit 3. Receipt digests are unkeyed; no whole-tree/hard-real-time, durable publication, CPU exhaustion or production acceptance.

[R28-CA direct-machine-code fixed native resource guard](research/R28-CA.md): New 27,980-byte literal static x86-64 resource guard embeds exact 25,357-byte frozen dispatcher; direct prlimit64 soft/hard set-and-readback with no inherited ceiling raise, close unrelated FDs, no_new_privs, sealed byte-exact memfd handoff to fixed authority only. No external prlimit in normal launch. 15 actual case groups and 10 evidence groups, three altered binary refusals, independently verified live memfd digests and six seals, exact fresh replay and unchanged authority. External deadline test only; CPU exhaustion, native wall supervision and production remain unaccepted.

[R28-BZ enforced native resource profiles and failure recovery](research/R28-BZ.md): Actual external prlimit kernel soft/hard readbacks on frozen native dispatcher/sealed memfd. Normal 64 MiB AS/4 MiB FSIZE/512 FD/2 CPU seconds/zero core profile admits 1 MiB build and inspect. Four constrained refusals (2 MiB AS, 512 KiB FSIZE, 128 FD, blocked-input owned-child 250 ms deadline); four exact bounded rebuild/inspect recoveries, unchanged authority and exact lab fixture. Nine scenario groups, 10 evidence groups, fresh replay. CPU exhaustion and cgroup hard limit not qualified; external lab only, no delivered runtime or managed change.

[R28-BY native and optional process-tree resource evidence](research/R28-BY.md): 18 exact native build/inspect operations via fixed direct dispatcher; 321 post-exec live samples (106 dispatcher/215 sealed memfd), small build max sampled RSS 856 KiB, 1 MiB build max 3,120 KiB RSS/PSS; wait4 maxrss 18,192 KiB may include pre-exec launch high-water. Two actual 63-case wire suites, 1,138 process-tree samples (1,120 complete observed, 18 raced), max observed complete RSS 156,896 KiB. Four illustrative lab budget checks pass and 11 evidence groups; no cgroup peak, equivalent performance comparison, hard memory budget or production guarantee.

[R28-BX actual candidate process and loader footprint](research/R28-BX.md): Actual same-host optional Python stdio server footprint: three sequential 63-case wire runs (189 cases), nine parent-side checkpoints; median idle/initialized/post-workload RSS 5,792/56,848/68,044 KiB, PSS 4,920/55,869/67,065 KiB; largest sampled kernel VmHWM 79,712 KiB. 42 server mapped ELF files (46,003,912 logical bytes; two candidate ELFs validated against SBOM), zero unresolved file-backed mappings. Exact fixture and candidate rechecked; 12 evidence groups, strict production exit 3. Single process only; no native core, tree/cgroup, target-host or production resource guarantee.

[R28-BW candidate SBOM, license inventory and footprint](research/R28-BW.md): Exact candidate SBOM and CycloneDX-shaped 1.5 exchange export from pinned same-host tree: 29 packages, 47 edges, 973 files, 29,218,074 logical file bytes; 23 license-expression and six legacy-only declarations, 33 notice/license/author files, zero unmatched declared license files; four ELF shared objects (20,425,808 bytes, included in total), direct DT_NEEDED only. Six omitted external RECORD rows retained as exclusions. 15 inventory test groups and predecessor evidence audit; no formal schema validation, independent legal/security certification, process memory measurement or managed deployment.

[R28-BV release gate evidence consolidation](research/R28-BV.md): All 27 frozen gate dispositions and the 2,993 historical lab baseline retained; 15 recent inputs pinned and cross-linked; 14 evidence groups including tamper, false promotion and strict exit 3; actual predecessor backup-only replay. Fresh public certifi tag lookup still matches attested commit but reports bad_cert; no fresh OSV query or managed change. Next evidence classified into seven lab-scope, ten mixed, six owner/external, two external and two deferred gates. Production NOT_ACCEPTED.

[R28-BU owner decision and backup-only recovery rehearsal](research/R28-BU.md): Same-host external lab decision and backup-only recovery: 27 checks including exact independent backup, fail-closed scope/state/integrity refusals, deliberately corrupted original installation and distribution, fresh disabled restore, interrupted restore refusal, 112 restored JWT and 63 stdio cases. No managed changes or production authorization; the backup covers only the pinned candidate package tree.

[R28-BT isolated candidate distribution and rollback qualification](research/R28-BT.md): 29 packages, 47 dependency edges, 973 files (29,218,074 bytes), canonical package-tree identity, private distribution and fresh venv installation; 27 qualification checks including 112 JWT and 63 stdio cases, stale-state and tamper refusal, injected pre-rename failure, rollback to DISABLED. This external same-host lab harness does not launch services, modify the managed environment, certify physical/accessibility readiness or authorize production.

[R28-BS authorized candidate OSV screening](research/R28-BS.md): actual explicitly approved 29-version candidate batch returned HTTP 200, 29 complete empty results, zero advisory references versus original 34. Exact request/response retained; eight evidence groups and predecessor actual 224-case replay pass. Prior full historical regression verified on unchanged frozen predecessor, not rerun in this milestone. Candidate is not deployed; historical unresolved fixed-event group preserved, no comprehensive security or production certification. Dependency gate remains BLOCKED; native runtime/frozen release unchanged.

[R28-BS-B local synthetic claim-verification matrix](research/R28-BS-B.md): across module/instance decode/decode_complete pairs and seven invalid input categories, 112 cases per version. Baseline options mutation in 112/112 and reuse rejected 16/112; candidate options preserved and rejected 112/112; both rejected 112/112 with explicit fresh strict options. Actual pinned fresh private candidate replay and four evidence groups pass, no new OSV query, no upstream fix or production claim. Native runtime/frozen release unchanged; dependency gate remains BLOCKED.

[R28-BS-A offline historical advisory reconciliation](research/R28-BS-A.md): checked all matching captured PyPI ranges and explicit affected lists against exact BR candidates. 32/34 references and 19/20 alias groups past historical fixed events, two references in one PyJWT group past last-affected with no fixed event, no candidate within captured ranges. Eight offline groups pass; previous BR new-only replay passes, full predecessor regression previously verified and frozen. Fresh OSV candidate scan remains unperformed pending explicit authorization; new advisory count unknown, no remediation or production acceptance, native runtime unchanged.

[R28-BR isolated optional dependency remediation candidate](research/R28-BR.md): exact MCP 1.30.0 and PyJWT 2.15.0 public wheels and official online publisher attestations verified; private no-system-site venv with verified member copies and pinned certifi wheel, 29 distributions/47 unchanged edges. Actual network-namespace 63-case stdio replay matches frozen native suite. Baseline JWT options mutation observed, candidate did not mutate in the narrow diagnostic; seven strict negative claim tests pass. Eight evidence groups and actual replay, strict exit 3; candidate OSV scan requires new authorization, no managed deployment or runtime/frozen-release change. Dependency gate BLOCKED.

[R28-BQ authorized optional dependency vulnerability screening](research/R28-BQ.md): actual OSV HTTP 200 for 29 exact PyPI versions, 34 advisory references across two packages, 20 alias-connected groups (MCP 1.29.0: five; PyJWT 2.13.0: fifteen). 27 packages returned no references, not a clean-bill claim. All 34 public details captured and audited; one PyJWT group lacks a fixed event. Eight offline evidence groups, strict exit 3; no patch, reachability, managed installation authorization or production certification. Dependency gate BLOCKED; native runtime/frozen releases unchanged.

[R28-BP CA-bundle composition and dependency screening boundary](research/R28-BP.md): reconstructed the actual 227,873-byte system bundle exactly from 148 enabled and four local certificates; 152 system vs 120 upstream PEM bodies, 110 overlapping. All 29 optional dependency versions match local metadata. Eight actual-host groups, strict exit 3; external vulnerability screening not queried pending explicit authorization, substitution authorization and X.509 trust remain unverified. No runtime or frozen-release change, dependency gate BLOCKED.

[R28-BO exact published-wheel publisher attestation](research/R28-BO.md) is real external provenance progress: official 10,005-byte PyPI provenance fetched, pinned and retained; official pypi-attestations CLI succeeded, stricter production-online Sigstore policy verifies exact certifi wheel, issuer, repository, source commit, tag, workflow and invocation. Eight groups including real cryptographic wrong-commit/tag/subject/signature refusals. Current Git tag target matches commit but GitHub tag signature remains unverified (bad_cert). Managed installation authorization and other external gates still pending, dependency gate BLOCKED, strict exit 3, native runtime/frozen releases unchanged.

[R28-BN published wheel and installed-member comparison](research/R28-BN.md) is partial external-gate progress: actual 136,464-byte certifi 2026.10.19 wheel independently matches the published SHA-256 and all 11 hashed RECORD members. Current installed package: 10/11 match, sole CA symlink discrepancy; all 11 expected RECORD rows match upstream, 19 installed paths, two matching hashed extras and five unhashed bytecode files. Official pinned pypi-attestations verifier attempted in isolated scratch, Integrity API DNS blocked before verification. Eight actual-wheel groups (seven offline plus one real replay), strict exit 3. Installation authorization and publisher attestation remain unverified; dependency gate BLOCKED, no native runtime change or external promotion.

[R28-BM upstream dependency source review](research/R28-BM.md) is partial external-gate progress: independently retrieved exact certifi 2026.10.19 release source CA at the PyPI-listed publisher commit; 238,856 bytes and SHA-256 match historical installed RECORD precisely. Actual managed 227,873-byte symlink still matches the system bundle, not RECORD. Pinned published wheel digest and read-only ZIP/RECORD verifier, seven bounded test groups; actual wheel and installation authorization not verified. Strict exit 3, dependency gate remains BLOCKED; no native runtime, certificate or trust-store modification, no external promotion.

[R28-BL independent evidence audit and external readiness](research/R28-BL.md) is bounded cloud verified: all 27 historical gate dispositions unchanged, 26 referenced evidence files and ten pinned inputs reverified, 2,993 historical supported lab baseline retained. Complete private archive rechecks every signed review against exact challenge/manifest/nonce and BJ portable content, explicitly retains signed rejection and never upgrades recorded origin to a fresh origin check. Eleven lab groups include valid signatures over false evidence binding refused by archive audit. Strict production remains exit 3; no real physical/hosted/production acceptance or native runtime change. Next actionable gate requires actual authorized external evidence.

[R28-BK independently signed candidate review ledger](research/R28-BK.md) is bounded cloud verified: owner-pinned Ed25519 policy, distinct reviewer, signed exact challenge and manifest hashes, original native recheck versus portable content, contiguous hash-chain, replay refusal and external owner checkpoint. Nine lab test groups pass including the actual private Xorg BJ candidate; strict acceptance still exits 3. Externally retaining the latest checkpoint is essential against truncation. No real owner/reviewer keys or physical witness, accessibility, hosted or production acceptance; native runtime and frozen release artifacts unchanged.

[R28-BJ owner-local authorization and acceptance packet hardening](research/R28-BJ.md) is bounded cloud verified: separate external owner/reviewer tool normalizes equivalent xauth cookie records, rejects distinct/malformed/remote records, seals eight reviewed native images and admits explicit local session only. Both exact GUI rows, clean actual native statuses, journal, evidence tiers and report; original inode-bound native recheck distinct from portable byte/semantic validation. 12 groups including 2 actual private Xorg owner bridges, real generated xauth, challenge and rehashed packet refusal. No new native runtime, credential output, policy bypass or physical witness. Frozen releases and 2,993 external acceptance baseline unchanged; no physical, hosted or production certification. Next: R28-BK independent acceptance-review and evidence-ledger contract.

[R28-BI native desktop session integration](research/R28-BI.md) is bounded cloud verified: 34,757-byte literal native ELF seals embedded AN leased publisher and exact verified BH FD10 before GUI; BF FD8 and BG FD9 pinned then independently re-admitted downstream. Explicit authorized socket/cookie exclusive to publisher; actual publisher 0/8 and BH 0/10 preserved in final status report, 0 only when both 0. 28 groups (17 native, 5 actual private Xorg, 6 installed native author), all four status combinations under real faults, wrong-cookie refusal, image pins, no-replace, exec denial, cancellation and delivery faults. No credential discovery, policy bypass, atomic multi-stage transaction or physical witness. Frozen releases and 2,993 external acceptance baseline unchanged; no physical, hosted or production certification. Next: R28-BJ owner-local authorized session admission and acceptance packet hardening.

[R28-BH native intent selection and workflow dispatch](research/R28-BH.md) is bounded cloud verified: 26,181-byte literal native ELF seals embedded AO and exact verified BG supplied on FD9; BF FD8 is pinned before planning and independently re-admitted and sealed by BG. Strict canonical planner report parser selects only explicitly named eligible recovery intent, no caller-computed token; actual normal waits, bounded capture, deadline and exact BG report. 25 groups (15 native, 4 actual private Xorg, 6 installed native author), including 256-name capacity, malformed/ambiguous intent, stale-token non-success, image mutation, no-replace and cancellation. Initial GUI remains separate; frozen releases and 2,993 external acceptance baseline unchanged; no physical, hosted or production certification. Next: R28-BI native desktop-session integration and acceptance-boundary qualification.

[R28-BG native two-tier recovery workflow](research/R28-BG.md) is bounded cloud verified: 37,381-byte literal native ELF seals embedded AS/AU/AV and runtime size/SHA-256 verifies the exact 46,205-byte BF image supplied on held FD8 before any recovery child. Native first-tier recovery, guarded publication, independent inspection and digest/identity/actual wait handoff into native BF, exact final report, no intermediate interpreter. 30 groups (20 native, 4 actual private Xorg, 6 installed native author); all fourteen sync boundaries, sealed source mutation, actual child exec denials, no-replace, cancellation and SIGKILL. Caller intent token and GUI remain separate. Frozen releases and 2,993 external acceptance baseline unchanged; no physical, hosted or production certification. Next: R28-BH native intent selection and workflow dispatch.

[R28-BF native stored supervised resync workflow coordinator](research/R28-BF.md) is bounded cloud verified: 46,205-byte literal native ELF seals four exact pinned R28-AZ/BB/BC/BD child images, captures actual owned-child waits and bounded reports, seals captured supervisor envelope, and derives final digest and inode expectations from native admitted observations. Exact cross-stage reports, absolute deadline, cancellation and no replacement; 28 candidate groups (18 native, 4 actual private Xorg, 6 installed native author). Existing first-tier stored envelope required; no shell/Python runtime and no new nested receipt format. Frozen releases and 2,993 external acceptance baseline unchanged; external gates open. Next: R28-BG native first-tier recovery/publication coordination and handoff.

[R28-BE end-to-end native stored supervised resync workflow qualification](research/R28-BE.md) is bounded cloud verified: 16 actual private Xorg workflows (summary/profile across clean, uncertain GUI publication, both tiers prelink/postlink sync failure, final sync failure and SIGKILL), 32 actual busy and final native outcome chains. Unchanged native supervisors, independent verifiers, both publishers, stored inspectors and resync stages; actual emitted bytes and wait, explicit fresh admissions, no-replace, cross-context/identity refusals and exact target/evidence preservation. Python external test harness only; no new runtime binary or receipt format. Frozen releases and 2,993 external acceptance baseline unchanged; no physical, hosted or production certification. Next: R28-BF bounded native workflow coordination contract and implementation.

[R28-BD guarded native stored supervised resync durability recheck](research/R28-BD.md) is bounded cloud verified: 7,685-byte literal native ELF independently admits expected supervised body digest and publication identity under fourth held authority, with two exact bounded pre-sync reads, then ordered held file and directory syncs each followed by full guarded metadata and exact reread. 33 candidate groups (23 native, 4 actual private Xorg, 6 installed native author); stale inode, rehash attacks, actual sync/reread errors, byte/metadata/namespace and authority mutations at both sync boundaries, SIGKILL and fresh retry. No target access, namespace mutation or write; no physical durability or authenticated history claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open. Next: R28-BE end-to-end native stored supervised resync workflow qualification.

[R28-BC independent native stored supervised resync envelope inspection](research/R28-BC.md) is bounded cloud verified: 7,365-byte literal native ELF opens exact PZRSSUP1 under a fourth held directory with no-follow/nonblocking/no-atime, pins selected file metadata, independently validates nested R28-BA content and context between two exact bounded preads, checks all four authorities and reports observed name/device/inode/size. 28 candidate groups (18 native, 4 actual private Xorg, 6 installed native author); all byte corruptions/truncations, actual read/open races, metadata and authority mutations, SIGKILL and same-byte replacement identity. No writes, sync or child launch; current observations not proof of original publisher identity or physical durability. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open. Next: R28-BD guarded native stored supervised resync durability recheck.

[R28-BB guarded native supervised resync envelope publication](research/R28-BB.md) is bounded cloud verified: 7,685-byte literal native ELF adds full R28-BA admission before exact anonymous O_TMPFILE staging and atomic no-replace link into a distinct fourth held directory. Three ordered syncs with guarded exact rereads, inode/mode/owner/link/size/timestamp and four-directory checks. 30 candidate groups (20 native, 4 actual private Xorg, 6 installed native author); every corruption/truncation, actual pre/postlink faults, competing name, byte/metadata/namespace races, SIGKILL and report failure. No replacement, retry or cleanup; caller observation unauthenticated and physical durability unverified. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open. Next: R28-BC independent native stored supervised resync envelope inspection.

[R28-BA independent native supervised resync envelope inspection](research/R28-BA.md) is bounded cloud verified: 6,149-byte literal native ELF independently checks exact PZRSSUP1 framing, executable pins, outer and inner SHA-256, phase grammar, actual child-status relationships, canonical verifier JSON reconstructed and byte-compared, held authorities and caller-observed supervisor wait. 29 candidate groups (19 native, 4 actual private Xorg, 6 installed native author); every actual envelope byte flip and truncation, rehashed embedded corruption and JSON mutations, 1,344 status-counter combinations, real partial sync outcomes and post-envelope SIGKILL. No target access or launch; caller observation is not authenticated and no physical durability claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open. Next: R28-BB guarded native supervised resync envelope publication.

[R28-AZ integrated sealed native resync supervision](research/R28-AZ.md) is bounded cloud verified: 17,349-byte literal native ELF embeds exact R28-AX producer and R28-AY independent verifier in sealed memfds, captures exact receipt and actual owned-child wait statuses, and emits bounded PZRSSUP1 envelope. 30 candidate groups (20 native, 4 actual private Xorg, 6 installed native author), including real partial sync faults, both exec failures, SIGKILL, deadline/cancellation, parent death, seals, and pipe backpressure. No caller-supplied resync wait, no external executable fallback; historical caller context remains unauthenticated. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open. Next: R28-BA independent native supervised resync envelope inspection.

[R28-AY independent native resync outcome verification](research/R28-AY.md) is bounded cloud verified: 5,381-byte literal native ELF independently checks exact PZRSOUT1 framing, body SHA-256, phase grammar, expected names/token/digest/identities, held authorities and caller-observed raw resync wait status. 28 candidate groups (18 native, 4 actual private Xorg, 6 installed native author): 336 corruptions, 336 truncations, 1,344 counter combinations, actual partial sync faults and complete receipt followed by SIGKILL. No target access, sync or mutation; no authenticated provenance or physical durability. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open. Next: R28-AZ integrated sealed native resync-outcome supervision with owned-child wait.

[R28-AX native stored-envelope resync outcome reporting](research/R28-AX.md) is bounded cloud verified: 6,085-byte literal native executor retains independent R28-AW guarded resync and reports fixed 336-byte PZRSOUT1 receipt with actual admitted/attempted/completed/checked counters, explicit expected names, historical status, token, body digest, stored identity, directory identities and SHA-256. 34 candidate groups (24 outcome/fault/race/sink, 4 actual private Xorg, 6 installed native author). Actual both sync/reread failures, mutation, SIGKILL before and after complete record, closed pipe. No authenticated provenance, durable receipt log or physical durability claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AW native guarded stored-envelope resync](research/R28-AW.md) is bounded cloud verified: 6,405-byte literal native resync independently admits R28-AV evidence against explicit expected envelope body SHA-256 and stored device/inode, then held file and directory fsync with exact post-sync rereads and all three authority checks. 32 candidate groups (22 guard/resync/fault/race, 4 actual private Xorg, 6 installed native author). Actual prior publisher post-link sync failures independently resynced; both sync and reread faults, mutation and SIGKILL tested. No overwrite, target recovery, automatic cleanup or physical durability claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AV independent native stored-envelope inspection](research/R28-AV.md) is bounded cloud verified: 5,829-byte literal native read-only inspector independently admits stored R28-AT envelope, distinct explicit storage directory, no-follow owner-only single-link file, bounded O_NOATIME open, two exact preads with held/named metadata and directory checks. 27 candidate groups (17 inspection/fault/race, 4 actual private Xorg, 6 installed native author). Actual pre-open identity race, both read-boundary mutations and final recovery authority checks. Reports observed stored identity, not original publisher identity or past durability. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AU native atomic supervised-envelope publication](research/R28-AU.md) is bounded cloud verified: 5,829-byte literal native publisher independently admits exact R28-AT evidence, uses distinct explicit output directory, anonymous owner-only staging, exact rereads, file fsync, atomic no-replace link, linked file and directory fsync with repeated identity/byte checks. 28 candidate groups (19 publication/fault/race, 4 actual private Xorg, 6 installed native author). Actual competing native publishers, each sync failure, post-link mutations and SIGKILL. No automatic cleanup, authenticated provenance or physical durability claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AT independent native supervised envelope verification](research/R28-AT.md) is bounded cloud verified: 4,741-byte literal native verifier independently admits outer digest, pinned image identities, raw child statuses, inner receipt semantics and exact canonical JSON against explicit name/token/directory identities and caller-observed supervisor raw status. 34 candidate groups (24 verification/fault/race, 4 actual private Xorg, 6 installed native author). All 619 baseline corruptions and truncations, rehashed nested/pin/JSON mutations, 500 phase tuples, actual post-envelope SIGKILL refusal. Historical consistency only, no authenticated provenance or current state claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AS sealed native recovery supervision](research/R28-AS.md) is bounded cloud verified: 18,437-byte literal native supervisor embeds and seals exact R28-AQ and R28-AR, captures exact receipt and actual owned-child raw wait4 status, seals receipt for independent verification and emits PZWSUP01 envelope with both actual statuses, exact receipt/JSON, pinned image IDs and SHA-256. 36 candidate groups (26 supervision/fault/race/sink, 4 actual private Xorg, 6 installed native author). Actual execveat, seal, crash, deadline/cancellation and closed/full pipe probes. No caller-supplied wait status, arbitrary launch, operation-wide parent lease or physical durability claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AR independent native outcome verification](research/R28-AR.md) is bounded cloud verified: 3,909-byte literal native verifier checks exact 208-byte receipt and EOF, SHA-256, complete phase semantics, explicit caller token/name/directory identities and caller-observed raw Linux waitpid status. 31 candidate groups (21 independent verification/fault, 4 actual private Xorg, 6 installed native author); all 208 single-byte corruptions, 208 truncations, 500 uncertain-phase tuples; actual SIGKILL after full receipt before exit refused. Canonical consistency JSON; exit 10 for admitted non-success; no target sync or claim of authenticated status origin. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AQ native guarded recovery outcome reporting](research/R28-AQ.md) is bounded cloud verified: 9,285-byte literal native executor emits a fixed 208-byte PZWOUT01 record with input token, basename, explicit directory identities, outcome and attempted/completed/checked sync phases, final reread bit and SHA-256. 36 candidate groups (26 outcome/fault/race/sink, 4 actual private Xorg, 6 installed native author). Real sync/output barriers, closed/full pipe, filesystem FIFO and failure at every sync stage; delivery failure exit 14 distinct from recovery result. No authenticated/durable event log, automatic cleanup, or physical durability claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AP native guarded plan-token recovery](research/R28-AP.md) is bounded cloud verified: 8,709-byte literal native executor acquires fresh exclusive dual-directory leases, independently admits exact journal and bundle, recomputes PZWPLAN1 intent, refuses stale tokens before sync, and checks held/named metadata and journal after each of four ordered syncs. 31 candidate groups (21 guarded admission/fault/race, 4 actual private Xorg, 6 installed native author). Real kernel sync barriers, mutation at every stage, SIGKILL retry and exact byte preservation. No automatic cleanup, secret/one-time token, uncooperative exclusion or physical durability claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AO native lease-aware recovery planning](research/R28-AO.md) is bounded cloud verified: 18,693-byte literal native planner, shared operation-lifetime leases, four name scans, two classification/intent passes and final metadata sweep. 24 candidate groups (14 planning/fault/race, 4 actual private Xorg, 6 installed native author). Only independently matched pairs receive SHA-256 retry intent; unresolved evidence retained without mutation. No authorization, recovery execution, atomic snapshot or physical durability claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AN native operation-lifetime cooperative leases](research/R28-AN.md) is bounded cloud verified: 27,589-byte publisher, 7,877-byte recoverer and 16,365-byte unified inventory, distinct independently opened directory OFDs, nonblocking exclusive publisher/recovery and shared inventory flock across operation lifetime. 43 candidate groups (25 lease/contention/crash/fault/boundary, 4 actual private Xorg, 14 installed native author). Actual reader sharing, writer exclusion, borrowed lock preservation and SIGKILL release; no lockfile or mandatory exclusion of uncooperative writers. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AM native unified recovery inventory report](research/R28-AM.md) is bounded cloud verified: 16,013-byte literal native coordinator embeds and seals exact R28-AL scanner/classifier, four identical name scans, two full classification passes with before/after metadata and final metadata sweep, one staged canonical report only on observed stability. 25 candidate groups (15 unified inventory/fault/race, 4 actual private Xorg, 6 installed native author). Six real concurrent mutation cases rejected; no atomic snapshot, target mutation, physical durability or external acceptance claim. Frozen releases and 2,993 acceptance baseline unchanged.

[R28-AL native read-only recovery inventory and classification](research/R28-AL.md) is bounded cloud verified: 8,133-byte classification and 3,717-byte bounded sorted-name inventory tools, distinct explicit directory authorities, independent absent/valid/invalid/indeterminate states, expected proof match/mismatch, 256-name union cap. 50 candidate groups (36 inventory/classification/fault/race, 4 actual private Xorg, 10 installed native author). No mutation/sync of target files or automatic cleanup; not an atomic snapshot or durable/authenticated acceptance. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AK native independent proof journal and recovery handoff](research/R28-AK.md) is bounded cloud verified: 27,269-byte literal native publisher and 7,557-byte recovery tool; distinct explicit directory authorities, exact 232-byte PZWAUT01 journal committed and synced before bundle publication, bound name/device/inode, recovery independently validates both. 56 candidate groups (42 dual-authority/fault/race, 4 actual private Xorg, 10 installed native author). Journal-only and uncertain phases retained; no missing bundle reconstruction, signature or physical durability claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.

[R28-AJ native exact-proof bundle recovery](research/R28-AJ.md) is bounded cloud verified: 6,533-byte literal native static resync executable validates expected PZWRPL01 proof, held file and explicit directory identity, performs file/directory fsync and exact full-byte reread without replacement. 40 candidate groups (30 recovery/fault/race, 4 actual private Xorg, 6 installed native author), real post-link uncertainty recovery and deterministic concurrent mutation refusal. No authentication, physical durability, or external acceptance promotion; frozen releases and 2,993 acceptance baseline unchanged.

[R28-AI native atomic session bundle publication](research/R28-AI.md) is bounded cloud verified: 25,797-byte literal native publisher and 5,317-byte independent inspector; same-session PZWSES01 bundle, explicit directory authority, anonymous owner-only staging, no-replace link, file and directory sync. 41 candidate groups (27 publication/inspection, 4 actual private Xorg, 10 installed native author). Post-link failure is uncertain, no native resync yet; no physical/power-cut or authenticated provenance claim. Frozen releases and 2,993 acceptance baseline unchanged; external gates remain open.


**Project Zero DBES** is the complete direct-binary software engineering system under development. The **Project Zero SDK** is its versioned developer-facing kit of reusable native binary components, interfaces and verified tools; **Project Zero OS** is the separately scoped independent operating system now in its fifth verified native foundation milestone. See [DBES and SDK architecture](DBES.md).

Two calculators, a three-tab editor and a task board run on Linux x86-64. The application instructions were written as machine bytes. Linux loads the programs, and system libraries draw the interface. The research now asks whether larger applications can preserve user data and remain maintainable as features grow.

## Development progress

[R31-N](research/R31-N.md) adds native direct-byte SHA-256/RSA-2048 signed release admission, offline lab signing, root-signed persistent A/B policy, rotation to B, controlled rollback and A revocation across the two exact resident releases. The bounded VM lifecycle is verified; authentic historical trust-sector replay without a hardware monotonic anchor remains a demonstrated open security requirement. [Media and tests](os31n/).

[R31-M](research/R31-M.md) adds direct-byte native UEFI provisioning of an explicitly claimed, otherwise-empty 64 MiB disk: full preimage admission, deterministic GPT/FAT32 ESP and release partition, ordered data/header flush, exact full readback, last-sector identity publication and interrupted-write resume. Actual VM provisioning and subsequent R31-L installation/update/rollback are qualified. [Provisioning images and tests](os31m/).

[R31-L](research/R31-L.md) implements native UEFI installation onto a provisioned deployment disk, A/B release selection, exact immutable payload admission, ordered flush/readback, update and rollback, and process-loss recovery. The VM release qualification is verified; physical hardware/security qualification remains open. [Release images and tests](os31l/).

[R31-K](research/R31-K.md) passes bounded OS-11: exact immutable PZFS application admission, separate authenticated Ring 3 execution domain, native SDK UTF-8 and numeric services, bounded PIT/syscall scheduling, fault containment and complete mapping revocation/scrub. Actual QEMU acceptance and independent CPU/VM oracles; [image and replay](os31k/) · [actual scanout](os31k/apps-screen.png).

[R31-J](research/R31-J.md) passes bounded OS-10: native VGA admission and 300 UC/NX supervisor framebuffer pages, keyboard-controlled overlapping window composition, exact pinned English/Bengali SDK rendering, actual QEMU scanout and isolation. 256/384 MiB GUI, independent full-frame model, five driver profiles and prior regression verified. [Image and replay](os31j/) · [Actual screenshot](os31j/screen-initial.png). **10/12 OS gates passed (83.3% by count).**

**[R31-I](research/R31-I.md) passed OS-09 in the bounded QEMU/i440FX/OVMF NE2000 isolated-network profile.** Native NIC admission, PIO ring I/O, fixed-peer ARP/IPv4/UDP, checksum and packet refusal, real Ring 3 isolation and fail-closed device lifecycle. Actual isolated 175-frame wire replay, independent driver oracle and fault/degraded profiles; PZFS and console preserved. **9/12 OS gates passed (75% by count).** [Boot image](os31i/project-zero-r31i.img.gz) · [ABI and replay](os31i/) · [Evidence](os31i/network_check.log) · [Gate ledger](os31/ARCHITECTURE.md)

**[R31-H](research/R31-H.md) passed OS-08 in the bounded QEMU/i440FX/OVMF PZFS profile.** Native file/directory records and namespace operations, ordered ATA flush, transactional commits and cold recovery. Actual five crash phases, exact disk and fail-closed invalid snapshot tests. At that checkpoint 8/12 OS gates had passed (66.7% by count). [Lab image](os31h/project-zero-r31h.img.gz) · [Mount-only image](os31h/project-zero-r31h-service.img.gz) · [ABI and replay](os31h/) · [Evidence](os31h/verification.log) · [Gate ledger](os31/ARCHITECTURE.md)

**[R31-G](research/R31-G.md) passed OS-07 in the bounded QEMU/i440FX/OVMF device profile.** Read-only PCI discovery, protected device inventory, native ATA PIO block admission/read/write/flush/close, COM1 console, and translated PS/2 keyboard event records with reusable native FIFO and mailbox. Actual hardware-device emulation, whole-disk and CPU/configuration readback oracles, clean refusal and independent live input/overflow tests passed. At that checkpoint 7/12 OS gates had passed (58.3% by count). [Boot image](os31g/project-zero-r31g.img.gz) · [ABI and replay](os31g/) · [Evidence](os31g/verification.log) · [Gate ledger](os31/ARCHITECTURE.md)

**[R31-F](research/R31-F.md) passed OS-06 in the bounded single-CPU QEMU/OVMF profile.** Kernel-published generation-tagged endpoint rights, task identity derived from the current protected CR3 and task record, native scalar FIFO send/receive, permission denial, revocation and queued-message purge. Actual CPL3 audit records match an independent CPU-trace-driven oracle; continued operation on an unaffected endpoint is verified. At that checkpoint 6/12 OS gates had passed (50% by count). [Boot image](os31f/project-zero-r31f.img.gz) · [ABI and replay](os31f/) · [Evidence](os31f/verification.log) · [Gate ledger](os31/ARCHITECTURE.md)

**[R31-E](research/R31-E.md) passed OS-05 in the bounded single-core QEMU/OVMF integer-task profile.** Ten private task roots, Ring 3 execution, hardware PIT-driven round-robin context switching, TSS.RSP0 and IST transitions, guarded user stacks and isolated fault termination. Two workers computed exact results across preemption; eight faulting tasks retired independently. At that checkpoint 5/12 OS gates had passed (41.7% by count). [Boot image](os31e/project-zero-r31e.img.gz) · [ABI and replay](os31e/) · [Evidence](os31e/verification.log) · [Gate ledger](os31/ARCHITECTURE.md)

**[R31-D](research/R31-D.md) passed OS-04 in the bounded single-core QEMU/OVMF profile.** Native GDT, TSS/IST, all 256 IDT gates, legacy PIC and PIT timer, real exception recovery and independent VM interrupt tests extend the protected resident from R31-C. At that checkpoint 4/12 OS gates had passed (33.3% by count). [Boot image](os31d/project-zero-r31d.img.gz) · [ABI and replay](os31d/) · [Evidence](os31d/verification.log) · [Gate ledger](os31/ARCHITECTURE.md)

**[R31-C](research/R31-C.md) passed OS-03 in the bounded QEMU/OVMF memory profile.** Project Zero owns its four-level page tables, physical allocator and virtual arena with NX and supervisor WP enabled. An independent peak checkpoint verified 512 distinct arena mappings and all 2 MiB of contents. Actual controlled page faults were recovered; NX-disabled CPU and unarmed fault tests halted. At that checkpoint 3/12 OS gates had passed (25% by count). [Boot image](os31c/project-zero-r31c.img.gz) · [ABI and replay](os31c/) · [Evidence](os31c/verification.log) · [Gate ledger](os31/ARCHITECTURE.md)

[R31-B](research/R31-B.md) verified UEFI exit, private-stack resident entry and the serial event loop in QEMU/OVMF (OS-02).

[R31-A](research/R31-A.md) established the native record queue, resource checks, memory summary and preboot image. The [original EFI file](os31/BOOTX64.EFI) returns to firmware.

[R30-W native X11 SDK](research/R30-W.md) completes **14/14 gates (100%) for the owner-revised bounded Linux x86-64 / Xorg / pinned LTR English–Bengali profile**. The [GTK/Pango-free active kit](r30w/) contains **184 reusable records and 18 applications** (plus two native SDK tools); 17 prior applications preserved, three historic GTK editors excluded and retained in the R30-V release. Native default Unicode line opportunities, layout, viewport, real Xorg/XIM/XKB/clipboard, and lifecycle evidence passed. The original wider target remains 12/14 historically; XWayland and external IBus are explicitly deferred, not passed. General Unicode shaping/BiDi and production acceptance are outside the revised profile. OS implementation has not begun.

[R30-V native editing](research/R30-V.md) adds IDs 295–300 and a single-surface native editor with word wrapping, editing geometry, scrolling, pointer selection and extended pinned-font coverage. The [candidate kit](r30v/) contains **181 records and 20 applications**. Independent layout, geometry and pixel checks and 30 live Xorg editor groups, 15 desktop regressions and isolated XIM passed. All 181 native catalog selections and corrupt-digest refusals passed. **12/14 gates (85.7%)** remain verified. No direct Pango calls are used by the new editor, but GTK transitively loads Pango; actual XWayland and IBus remain blocked. OS work is deferred.

[R30-U native composition renderer](research/R30-U.md) adds ID 294 and a live native composition pane. The [candidate kit](r30u/) contains **175 records and 19 applications**. Independent verification matched 323,878,912 pixel bytes across 415 rendered views and 61 atomic refusal checks. Fifteen actual Xorg native presentation groups and 15 desktop regression groups passed. All 175 catalog selections and corrupted-digest refusals passed. **12/14 acceptance gates remain verified (85.7%)**. Actual XWayland and external IBus are blocked in the cloud; the upper editing surface retains Pango visual geometry. OS implementation remains deferred.

[R30-T native composition display](research/R30-T.md) adds ID 293 and the static ime-display client. The [candidate kit](r30t/) now has **174 records and 18 applications**. Native state-to-glyph projection passed 5,009 positive calls, 5,036 refusal checks and 455 end-to-end streams. All 174 catalog selections and digest refusals passed. A separate 18-check Xorg lifecycle regression passed; the actual XWayland owner runner is blocked in the cloud. **12/14 acceptance gates (85.7%)** remain verified; external desktop IME and native window integration remain open. No OS implementation has begun.

[R30-S native English and Bengali shaping](research/R30-S.md) adds two static clients and three reusable records. The [Linux x86-64 kit](r30s/) now contains **173 records and 17 applications**. The shaper matched HarfBuzz in 188,136 Bengali cases and 76,176 Latin pairs. The [component audit](r30s/audit/AUDIT.md) maps each ID to behavioral tests or data checks. **12 of 14 expanded SDK gates passed (85.7%)**. Actual XWayland and broader native text and IME interoperability remain open.

![Output from the native text-ink program](r30s/preview.png)

### Earlier milestones

**R30-C-M full official Unicode 15.1 line-break test-profile qualification:** [bounded native conformance/Xorg subgate verified](research/R30-C-M.md). 72 genuine entries (20 frozen + 46 additional RX + six R assets). Native LB28a completes all 47 valid-scalar raw classes; SG intrinsically invalid UTF-8. All 10,274 official vectors pass both native callable and actual linked CLI, zero excluded (Example 7 numeric tailoring). All 1,112,064 valid scalar maps and 2,048 encoded-surrogate refusals independently tested; 1,770 Indic context sequences, 8,836 class-context, 13,467 property-context, 6,000 mixed random, 2,000 exact legacy random cases. 16,000 staged transactions, 20 actual Xorg groups, 31 exact earlier rebuilds. [Actual native editor](r30cm/preview.png). Untailored default numeric policy, general shaping/bidi, IME, Wayland and accessibility remain open; full expanded SDK remains 1/14 gates.

**R30-C-N separate Unicode 15.1 default line-breaking policy:** [bounded native default-policy/Xorg subgate verified](research/R30-C-N.md). 74 genuine entries (20 frozen + 48 additional RX + six R assets), prior 72 unchanged. Native distinct IDs restore default LB13/LB25 while retaining the official Example 7 tailored profile. All 10,274 corpus inputs match the independent default oracle in callable and linked CLI; 34 maps differ from the official tailored expected result, and all tailored maps remain exact. 8,109 exhaustive numeric contexts, all 1,112,064 valid scalar maps, 16,000 staged transactions, 33 exact prior rebuilds and 20 actual Xorg groups. [Actual native editor](r30cn/preview.png). General shaping/bidi, IME, Wayland and accessibility remain open; expanded SDK remains 1/14 gates.

**R30-C-O mixed native Bengali punctuation, numbers and symbols:** [bounded native shaping/Xorg subgate verified](research/R30-C-O.md). 82 genuine entries (20 frozen + 54 additional RX + eight R assets); prior 74 unchanged. All 63 previously absent spacing punctuation/number/symbol scalars in the pinned Bengali font admitted as singleton rules; 442 base rules, 10,906 recipes, 536 used glyphs. Exact native cluster/position comparisons: 3,969 symbol pairs, 3,276 mixed contexts, 2,000 mixed documents, 136 actual CLI cases, 14,402 previous unit cases and 473 masks unchanged, 200 pixel oracles, 464 key cases. 16,000 staged transactions, 35 earlier executable rebuilds and 21 actual Xorg groups including mixed punctuation/currency paste, live keys and exact copy. [Actual editor](r30co/preview.png). Latin fallback, general shaping/bidi, IME, Wayland and accessibility open; expanded SDK remains 1/14.

**R30-C-P native Bengali–Latin fallback and kerning:** [bounded two-font LTR shaping/Xorg subgate verified](research/R30-C-P.md). 91 genuine entries (20 frozen + 61 additional RX + ten R assets); prior 82 unchanged. 276 fallback scalars/glyphs including all ASCII letters, 161 two-scalar canonical aliases, 3,392 nonzero native pair adjustments, 955 glyph namespace slots. All 76,176 fallback pairs and 9,614 cross-font contexts match independent HarfBuzz (caret-safe Latin liga/clig disabled, kerning enabled). 16,796 old primary unit cases and 536 old masks exact; 200 pixel oracles, 16,000 staged transactions, 37 exact prior executable rebuilds and 22 actual Xorg groups. Native mixed editor 994,296 bytes within unchanged 1 MiB ELF limit. [Actual editor](r30cp/preview.png). General shaping, bidi, IME, Wayland and accessibility remain open; expanded SDK remains 1/14.

**R30-C-Q Unicode bidi properties and paragraph level:** [R30-C-Q native Unicode bidi properties and paragraph level](research/R30-C-Q.md): 94 genuine catalog entries (20 frozen + 63 additional RX + 11 R); previous 91 unchanged. All 1,112,064 valid scalar property lookups, 91,707 official Unicode 15.1 BidiCharacterTest paragraph-level fields, 30,000 seeded direction checks and 110 actual native CLI cases passed. P2/P3 single-paragraph scope; general P1, X/W/N/I/L resolution, visual reordering and RTL editing remain open. Expanded SDK 1/14; no production or physical gate promotion.

**R30-C-R explicit bidi embedding, overrides and isolates:** [R30-C-R native explicit bidi levels and isolates](research/R30-C-R.md): 96 genuine catalog entries (20 frozen + 65 additional RX + 11 R), previous 94 unchanged. Native X1–X9 explicit stage: 23,324 exhaustive short class cases, 6,112 deep/seeded cases, 91,707 official CharacterTest paragraph/X9 cases, 770,241 official BidiTest mode X9 masks, 97 actual CLI cases. Intermediate explicit types/levels match a separate semantic oracle; official final levels/reorder, X10/W/N/I/L and RTL editing remain open. Expanded SDK 1/14; no physical/production gate promotion.

**R30-C-S isolating run sequences and boundary context:** [R30-C-S native X10 isolating run sequences](research/R30-C-S.md): 98 genuine catalog entries (20 frozen + 67 additional RX + 11 R), previous 96 unchanged. Sequence-head/next original indices, sos/eos, retained explicit levels and removal/head/tail flags. 23,324 exhaustive short, 3,112 deep/seeded, 91,707 official CharacterTest inputs, 770,241 BidiTest mode inputs match independent run-group graph oracle and official X9 masks; 352 inconsistent bit mutations refused, 97 actual CLI cases. Official final levels/reordering and W/N/I/L remain open. Expanded SDK 1/14; no physical/production gate promotion.

**R30-C-T native weak bidirectional types:** [R30-C-T native W1–W7 weak bidi type resolution](research/R30-C-T.md): 100 genuine catalog entries (20 frozen + 69 additional RX + 11 R), previous 98 unchanged. 23,324 exhaustive short, 2,032 deep/seeded, 20 hand-derived, 91,707 official CharacterTest inputs and 770,241 BidiTest mode inputs match the independent weak-type oracle and official X9 masks. Test-only I1/I2 on restricted strong/number subsets matches 91,771 official final-level fields; 352 corrupt explicit mutations refused, 97 native CLI cases. Full N/I/L and RTL visual editing remain open. Expanded SDK 1/14; no physical/production gate promotion.

**R30-C-U native paired bracket identification and N0:** [R30-C-U native BD16/N0 bracket pairing and direction](research/R30-C-U.md): 102 genuine catalog entries (20 frozen + 71 additional RX + 11 R), previous 100 unchanged. 63-entry bracket stack, overflow discard, canonical closing equivalents, ordered pair resolution and NSM inheritance. 640 bracket contexts, 3,600 randomized bracket cases, 91,707 official CharacterTest inputs and 770,241 BidiTest modes match independent N0 oracle; external test-only N1/N2, I1/I2 and L1 match all 861,948 official final-level fields. 97 native CLI cases. Those later rules and reordering are not yet native/verified; expanded SDK 1/14, no physical/production gate promotion.

[R30-D-A native reusable control state and rounded painting](research/R30-D-A.md): 116 genuine catalog entries (20 frozen + 85 additional RX + 11 R), prior 114 unchanged. Native reusable event/state engine and rounded painter, 6,745-byte SDK-linked offscreen application. 24 hand events, 60,000 randomized events, 250 independent frames / 768,000 pixels, 31 invalid cases, 2 maximum/alias cases, 1 query, 7 native CLI frames and 3 refusals pass. Button, checkbox, radio, toggle, slider, progress and card bounded subgate verified. English/Bengali text evidence retained; further language-specific expansion deferred. Full widget and text gates open; expanded SDK 1/14; no physical/production promotion.

**R30-C-Y native Arabic contextual shaping:** [R30-C-Y native Arabic joining, contextual glyphs and mark-base anchors](research/R30-C-Y.md): 114 genuine catalog entries (20 frozen + 83 additional RX + 11 R), prior 109 unchanged. All 1,112,064 Unicode 15.1 valid scalar joining types, 4,488 pinned Noto Naskh Arabic contextual glyph/advance choices, 2,566,404 font glyph-pair anchor queries, 11,310 exhaustive short run cases, 1,600 seeded runs, 340 HarfBuzz glyph sequences, 20 HarfBuzz mark offsets and 35 actual CLI cases pass. Explicit logical runs, single GSUB substitutions and GPOS mark-base anchor query; full required ligatures, mark stacking, bidi-to-glyph orchestration and RTL editing remain open. Expanded SDK 1/14; no physical/production promotion.

**R30-C-X native mark and mirror selection:** [R30-C-X native base-first mark and mirrored glyph decisions](research/R30-C-X.md): 109 genuine catalog entries (20 frozen + 78 additional RX + 11 R), prior 106 unchanged. Native same-line/equal odd-level base-first mark policy and L4 candidate/explicit font-mirror-required flag. All 2,224,128 valid scalar parity decisions and 70,231 mirrored scalar/level combinations match independent UCD oracle; 861,948 official L2 inputs with independent display oracle, 4,900 mark contexts, 2,400 multiline randomized cases, 97 actual CLI cases pass. Not official L3/L4 conformance or rendered glyph qualification. Full P1, contextual RTL shaping/mark positioning/editing remain open. Expanded SDK 1/14; no physical/production promotion.

**R30-C-W native multiline visual reordering:** [R30-C-W native arbitrary-line L1 and L2 visual maps](research/R30-C-W.md): 106 genuine catalog entries (20 frozen + 75 additional RX + 11 R), prior 104 unchanged. Arbitrary validated scalar line endpoints, bidirectional visual/logical maps, exact X9 sentinels, strict UTF-8 single-line wrapper. All 861,948 official Unicode 15.1 single-line final-level and reorder cases, 91,128 independent multiline cases, 2,064 deep/seeded, 97 actual CLI cases pass. L3/L4, full P1, directional shaping and RTL editing remain open. Expanded SDK 1/14; no physical/production promotion.

**R30-C-V native neutral, implicit and final single-line levels:** [R30-C-V native N1/N2, I1/I2 and single-line L1](research/R30-C-V.md): 104 genuine catalog entries (20 frozen + 73 additional RX + 11 R), previous 102 unchanged. 32-byte records retain N0 data, neutral-resolved type, implicit level and final single-line level. All 91,707 Unicode 15.1 CharacterTest and 770,241 BidiTest enabled-mode final-level fields match actual native output (861,948 total); 23,324 exhaustive short, 2,064 deep/seeded, 97 actual native CLI cases. Arbitrary line-boundary L1 and visual reordering/shaping/editing remain open. Expanded SDK 1/14; no physical/production gate promotion.

**R30-C-L contextual native Unicode line-breaking:** [bounded property/conformance/Xorg subgate verified](research/R30-C-L.md). 70 genuine catalog entries (20 frozen + 44 additional RX + six R assets). New pinned Unicode property data, native lookup, two-pass line map and transactional editor expand raw classes 34→42 of 48; 1,112,064 scalar property matches, 2,048 surrogate refusals, 8,368 applicable official Unicode 15.1 vectors pass (Example 7 numeric tailoring), 1,906 excluded vectors refused. 7,056 class-context, 11,163 property-context, 6,000 mixed random and 2,000 exact legacy random cases; 153 actual CLI successes, seven refusals, 16,000 staged transactions, 20 actual Xorg groups, 29 exact prior rebuilds. [Actual Bengali digit/danda editor](r30cl/preview.png). Remaining Indic classes, full/default line rules and general shaping/bidi/IME/Wayland are open; expanded SDK remains 1/14 full gates.

**R30-C-K expanded native Unicode line-breaking and punctuation editing:** [bounded conformance/Xorg lab subgate verified](research/R30-C-K.md). 66 genuine catalog entries (20 frozen + 41 additional RX + five R assets); now requires R30-C-I expanded selector. Two new direct-machine-code components expand raw line classes 17→34 of 48; 4,727 applicable official Unicode 15.1 vectors pass (previously 1,192), 5,547 other vectors explicitly refused. 4,624 class-context, 6,000 seeded mixed-context and 2,000 exact legacy random cases; 153 actual native CLI successes, 15 refusals; 16,000 transaction differential cases, 20 actual Xorg groups, 27 exact previous rebuilds. [Actual Bengali punctuation editor](r30ck/preview.png). Remaining classes, full UAX #14, general shaping/bidi, IME and Wayland remain open. Expanded SDK remains 1/14 full gates.

**R30-C-J actual native word-aware Bengali Xorg editing:** [bounded live word-aware editing lab subgate verified](research/R30-C-J.md). 64 genuine catalog entries (20 frozen + 39 additional RX + five R assets). New native transactional edit component 158 and actual 806,616-byte word-aware editor; preferred breaks, emergency grapheme wrap and live space-insertion reflow, dual caret affinities, cross-row clipboard and scroll/resize. 16,000 staged transaction differential cases, 18 specific transaction cases, 15 descriptor and two line-profile refusals, 19 actual Xorg interaction groups with independent pixel oracle and 26 exact prior executable rebuilds. [Actual native Xorg capture](r30cj/preview.png). Full UAX #14, general shaping/bidi, IME and Wayland remain open. Expanded SDK remains 1/14 full gates.

**R30-C-I expanded native SDK catalog admission:** [capacity lab subgate verified](research/R30-C-I.md). Separate 7,040-byte direct-machine-code selector raises capacity from 64 to 1,024 entries and 1 to 8 MiB total catalog bytes; 1 MiB selected/ELF and 32-component/256-relocation limits unchanged. 245 native SHA-256 and 98 native selector oracle cases, including 27 original and 27 maximum-catalog exact executable rebuilds; actual high-ID/ABI native caller outputs 579. Genuine catalog at that milestone remained 63 entries; frozen release unchanged. Full expanded SDK gates remain 1/14.

**R30-C-H native Unicode word-aware layout:** [bounded line-break and word-wrap lab subgate verified](research/R30-C-H.md). 63 candidate entries (20 frozen + 38 additional RX + five R assets), three native routines and Unicode 15.1 property data. All 1,112,064 Unicode scalar property lookups verified; all 1,192 applicable official 17-class profile vectors pass, 9,082 other vectors explicitly refused. 4,000 random maps, 1,800 synthetic and 500 shaped word layouts, 128 native CLI queries, 344,064 exact rendered pixels, 24 exact prior executable rebuilds. [Actual native comparison](r30ch/preview.png). Full UAX #14, live word-aware editing, general shaping/bidi, IME and Wayland remain open. Frozen catalog bound 64 entries at R30-C-H; the separate R30-C-I selector now qualifies expanded capacity. Expanded SDK full gates remain 1/14.

**R30-C-G actual native multiline Bengali Xorg editing:** [authenticated desktop lab subgate verified](research/R30-C-G.md). 59 candidate entries (20 frozen + 35 additional RX + four R assets). Two new native components implement transactional multiline edits and Enter/Up/Down keysym mapping; live wrapped text, both soft-boundary caret affinities, vertical navigation/selection, wheel scrolling, cross-row drag and LF-aware clipboard. 16,000 native transactions, 1,024 new keysym cases, 100,608 exact legacy keymap checks, 17 actual Xorg groups with independent full-frame pixel oracle, 23 byte-identical prior executable rebuilds. [Actual Xorg screenshot](r30cg/preview.png). Bounded pinned LTR Bengali profile; general shaping, bidi, word wrapping, IME and Wayland remain open. Expanded SDK remains 1/14 full gates.

**R30-C-F native multiline document layout:** [bounded native viewport subgate verified](research/R30-C-F.md). 57 candidate entries (20 frozen + 33 additional RX + four R assets); five new direct-machine-code components for LF paragraph shaping, whole-grapheme soft wrap, row-affinity caret stops, viewport hit/reveal and clipped blit. 22,400 hit and 22,400 reveal oracles, 1,800 blit oracles, 128 native CLI queries, 344,064 exact scene pixels, 21 exact previous executable rebuilds. [Actual native offscreen preview](r30cf/preview.png). Interactive multiline Xorg, generalized shaping/bidi, IME and Wayland remain open. Expanded SDK remains 1/14 full gates.

**R30-C-E actual native Xorg shaped Bengali editing:** [authenticated desktop lab subgate verified](research/R30-C-E.md). 52 candidate entries (20 frozen + 28 additional RX + four R assets). Native transactional shaping admission and Bengali UCS keysym adapters; actual editable text, click-to-caret, live forward/reverse mouse selection, keyboard grapheme navigation, Shift-click, clipboard and resized hit-testing. 12,000 native transactions, 32,768 Bengali keysym and 67,840 legacy mapping checks, 17 actual Xorg groups, 20 prior byte-identical executable rebuilds. [Actual Xorg screenshot](r30ce/preview.png). Bounded single-line 544px advance and pinned 32 px/em font profile; broader shaping, multiline, scrolling, bidi, IME and Wayland remain open. Expanded SDK remains 1/14 full gates.

**R30-C-D native visual cluster geometry:** [shaped LTR caret, hit-testing and selection lab subgate verified](research/R30-C-D.md). 50 candidate entries (20 frozen + 26 additional RX + four R assets). Three new native routines, 1,200 synthetic layout cases, 20,400 hit-test and 15,575 selection oracle checks, 143 actual native query cases, 204,800 exact scene pixels, 18 byte-identical previous executable rebuilds. [Native selection preview](r30cd/preview.png). Single-line 32 px/em Bengali profile; interactive shaped editing, general shaping, bidi and multiline remain open. Expanded SDK remains 1/14 full gates.

**R30-C-C bounded Bengali font shaping:** [font-derived native rules and variable-width glyph raster lab subgate verified](research/R30-C-C.md). 47 candidate entries (20 frozen + 23 additional RX + four R data assets). 13,030 native qualified unit matches against independent HarfBuzz, 28 words, five runs, 300 raster tests, 39 native CLI cases, 204,800 exact scene pixels and 16 byte-identical earlier application rebuilds. [Actual native offscreen preview](r30cc/preview.png). General OpenType shaping, bidi, interactive shaped layout and wider script support remain open; expanded SDK remains 1/14 full gates.

**R30-C-B Unicode 15.1 grapheme editing:** [default segmentation and authenticated Xorg editing subgate verified](research/R30-C-B.md). 42 catalog entries (20 frozen + 20 additional RX + two R data assets). Three new native routines and a pinned 15,656-byte Unicode property asset deliver whole-grapheme keyboard navigation, selection, deletion and clipboard editing. 1,161,842 new checks/groups passed, including all 1,187 official Unicode 15.1 boundary vectors, 14 exact prior executable rebuilds and 21 actual Xorg groups. Native 19,752-byte offsets CLI and 117,368-byte grapheme editor. [Actual desktop preview](r30cb/preview.png). Bengali conjunct and emoji cluster editing are verified, but Bengali/complex-script shaping, bidi, variable metrics, broader text layout/IME and Wayland remain open. Expanded SDK full gates remain 1/14.

**R30-C-A native editable desktop:** [keyboard and Xorg clipboard lab subgate verified](research/R30-C-A.md). 38-entry candidate (20 frozen + 17 additional RX entries + one read-only font asset). Two new reusable machine-code components power actual scalar editing, keyboard selection/navigation and bounded cross-client UTF-8 X11 CLIPBOARD. Native editor: 97,608 bytes including the 77,128-byte font asset. 87,626 new checks/groups passed, including 13 exact prior application rebuilds and 15 actual authenticated Xorg groups. [Actual desktop preview](r30ca/preview.png). At R30-C-A, grapheme/shaping/bidi and broader interoperability remained open; see R30-C-B above for subsequent grapheme progress.

**R30-C native text foundation:** [bounded text subgate verified](research/R30-C.md). 36-entry candidate (20 frozen + 15 new RX routines + one read-only font asset). Seven new direct-machine-code routines implement strict UTF-8, scalar boundaries, replacement, selection copy, glyph masks, lookup and fixed-cell measurement. 1,143,164 new checks/groups passed, including eleven exact prior application rebuilds and a 98,304-pixel native rendering oracle. [Native preview](r30c/preview.png). At R30-C, GUI keyboard navigation, desktop clipboard ownership, shaping and grapheme editing remained open; see R30-C-A above for subsequent bounded progress.

**R30-B native surface candidate:** [Xorg lab subgate verified](research/R30-B.md). 28-entry reusable SDK catalog (25 unchanged + three new native components). The 9,148-byte native surface app renders the original scene on an authenticated Xorg window, compares exact full-frame pixels at different phases and sizes, and qualifies bounded transport/refusal, oversized restoration and standard close. 4,072 new cases/groups and 88,290 prior cases passed. Native XWayland/Wayland qualification remains open; 1/14 complete expanded gates, unchanged. Independent typography/text work can proceed.

**Expanded reusable SDK: revised bounded acceptance complete.** [R30-A native graphics foundation](research/R30-A.md) verified five additional reusable direct-machine-code components, producing a 25-entry candidate catalog (20 frozen + 5 new). The 5,090-byte native demo demonstrates rounded creamy cards, layered translucent shadows, gradients, textured eased progress, bar charts and line graphs; seven actual native frames match an independent pixel oracle and nine legacy examples rebuild exactly. 88,290 cases passed. [Native frame preview](r30a/preview.png) · [Expanded SDK acceptance ledger](research/SDK-EXPANSION.md): **14/14 gates in the revised bounded Xorg English/Bengali profile (100% by count)**. Historical broader profile 12/14; XWayland and external IBus deferred.

**SDK functional acceptance: 7/7 bounded Linux x86-64 lab gates verified at R26-G.** [SDK acceptance plan](research/SDK-PLAN.md) · [R26-G integrated SDK kit and evidence](research/R26-G.md). Version 1.1.0-lab.1 includes 20 canonical components, six pinned catalogs, ten native example/request pairs and exact frozen native Core/selector; 72,570 B archive, 4,693 prior regression and 468 integrated case groups per final acceptance sequence. [R27-B versioned model-neutral authoring](research/R27-B.md) is lab verified: exact PZ-AUTHOR/1 (11 entries) and PZ-AUTHOR/2 (20 entries), 5,920 B native sealed gateway, 126 case groups including real MCP 1.29.0 stdio, historical ByteTally replay, explicit repair and non-executable save. Existing R27-A/R28-D and R28/R29 release evidence remain unchanged. [R27-C client interoperability](research/R27-C.md) is partially verified: 59 independent Node MCP wire groups and 16 actual Codex CLI/app-server registration/discovery groups passed; 126 R27-B regression groups replayed. Actual Codex read-only thread and tool calls are blocked by bubblewrap namespace permissions. Hosted model-generated workflow and physical Ubuntu desktop acceptance remain unverified; strict replay and sanitized evidence recipe provided. [R24-E independent CSV Profile](research/R24-E.md) is lab verified: 2,724-byte static native CSV validation/profile CLI, 8 reused SDK components, 2,224 case groups, exact one-byte native forward/inverse repair, real no-library/no-procfs isolated rebuild, actual local MCP and 90 native-only resource trials. R27-C external gates remain open. [R28-F integrated DBES 1.1 candidate](research/R28-F.md) is unsigned lab-verified: 222,799-byte deterministic archive, 164 files/42 directories, full preserved legacy RC2 and current SDK, current native author gateway and CSV Profile, separate 62,980-byte literal native exact-tree verifier, 497 case groups including isolated native execution and both local MCP generations. [R28-G native DBES 1.1 lifecycle](research/R28-G.md) is unsigned lab-verified: literal static deploy (138,161 B) and recovery (47,859 B), exact unchanged R28-F archive admission, exclusive staging, no-replace publication, guarded residue recovery, explicit published resync, 348 test groups including 20 actual SIGKILL checkpoints and isolated native lifecycle/current and legacy execution. [R28-H authenticated DBES 1.1 activation and rollback](research/R28-H.md) is signed lab-verified: 102,576-byte literal native anchored Ed25519 transition manager, separate root/keyring/state/anchor names and magics, exact frozen RC2 baseline and current 1.1 profile, 2,498 verified lifecycle/failure groups including 36 actual SIGKILL checkpoints and isolated sealed Core. Old R29-D authority remains unchanged; production key custody, coordinated rollback prevention and external acceptance remain open. [R28-I authenticated active SDK and author admission](research/R28-I.md) is signed lab-verified: 65,712-byte literal native read-only manager; exact active 1.1 authority/tree, fixed catalogs/ABI, sealed R27-B gateway, output isolation, 1,015 native + 27 actual CLI/MCP case groups, including no-procfs isolated execution and session deactivation. Admission locks are not operation-wide leases. [R28-J operation-lifetime native and host authoring leases](research/R28-J.md) is signed lab-verified: 65,712-byte literal manager directly launches exact sealed SDK/Core with shared parent/anchor/root leases through tool exit, 712-byte authenticated snapshot receipt, optional per-operation host transaction and descriptor-relative exclusive save, 1,047 native + 67 host/MCP case groups. Real blocked tools, concurrent readers, rollback/keyring refusal, SIGKILL release and competing publication verified. [R28-K detached DBES control-plane distribution](research/R28-K.md) is digest-pinned public lab verified: 478,431-byte deterministic archive, 21 files/5 directories including five exact native tools and both unchanged payload archives; separate literal static native deployment (27,399 B) and recovery (9,909 B), 270 case groups with actual clean isolated signed lifecycle, leased authoring and installed CLI/MCP. Archive itself is not separately signed; trusted bootstrap required. [R28-L verified native control-plane execution dispatch](research/R28-L.md) is digest-pinned public lab verified: 25,357-byte static literal dispatcher, 48 fixed selectors across five native tools, exact 21-file/5-directory control tree, selected tool/payload sealing, disjoint descriptor authority, 218 case groups including all selectors in minimal isolated runtime, 14 syscall-denial and actual mutation/checkpoint/lock trials. Control leases cover dispatch only; R28-J retains active-authority operation leases. Optional host CLI/MCP not routed through this dispatcher. [R28-M verified native dispatch for optional CLI/MCP](research/R28-M.md) is public lab verified: exact unchanged R28-L dispatcher sealed once per host operation, fixed native author selectors and fresh installed control verification for each subcall, five operation-lifetime cooperative leases, exact control/dispatcher receipts, native final pre-publication control recheck. 87 host/MCP + 53 security groups, 218 R28-L prior regression groups replayed exactly. Optional trusted host overlay only; no new native instructions or frozen archive changes. [R28-N detached reproducible host-overlay distribution](research/R28-N.md) is digest-pinned public lab verified: 28,645-byte canonical archive, 13 files/4 directories, exact R28-M host scripts and unchanged R28-L dispatcher, new literal native deploy (21,479 B) and recovery (7,852 B) with separate PZHOIR01 domain, strict compatibility/bootstrap metadata. 225 new package/native/integration groups, 140 installed R28-M and 218 R28-L prior groups replayed exactly. Separate trusted bootstrap, not production signature; optional host source/interpreter remains trusted after inspection. [R28-O native verified host-overlay source admission](research/R28-O.md) is public lab verified: 10,216-byte static literal admitter, full 13-file/4-directory verification, 30,144-byte sealed exact source snapshot, separately trusted optional launcher independently checks immutable received source bytes, overlay lifetime leases, descriptor-rooted dispatcher and disjoint overlay authority guard. 203 new groups, full 583-group R28-N prior regression replayed; original archive, host source and native dispatcher unchanged. Optional trusted interpreter/dependencies and procfs anchor remain. [R28-P reproducible verified host-launch kit](research/R28-P.md) is digest-pinned public lab verified: 20,397-byte canonical archive, 13 files/4 directories, exact R28-O admitter and launcher plus upstream trust records, new literal native deploy (21,548 B) and recovery (7,909 B), independent compatibility/source-snapshot verification. 247 new groups, 74 installed R28-O groups and 786 full prior regression groups replayed. Trusted bootstrap/interpreter and optional procfs remain; no production signature. [R28-Q coherent unified DBES delivery](research/R28-Q.md) is digest-pinned public lab verified: 16-member flat delivery set (652,911 file bytes), three frozen archives and six frozen native bootstraps, new 13,032-byte literal static release dispatcher with 26 fixed selectors, exact full-set preflight and sealed selected tool/archive. 149 new groups, 74 installed R28-O replay and 1,107 full prior regression groups. No extra enclosing archive or cross-plane atomicity; production, physical and hosted gates remain open. [R28-R release acceptance audit](research/R28-R.md) is bounded lab verified: current native-installed independent Node 63 groups, real Codex discovery 16 groups (read-only thread blocked), 17 synthetic receipt and 11 gate-ledger groups; 107 new passing groups plus 1,330 full R28-Q prior regression. 20-gate qualitative ledger, native/optional dependency footprint, one certifi RECORD mismatch, physical preflight blocked and actual hosted provider provenance open. No new native bytes or packaging layer. DBES production not accepted, OS not started. [R28-S native GUI keyboard/focus and standard window-close](research/R28-S.md) is bounded lab verified: distinct 7,661-byte static Inventory Tally v3, nine focus stops, actual X11 keyboard/mapping/pixel and WM close protocol, exact installed native MCP build/repair/save. 105 milestone groups (30 native/author, 47 new X11, 28 compatibility), 28 frozen GUI replay and 1,437 prior passing groups; prior release untouched; physical/desktop WM/AT-SPI and production/hosted gates remain open. [R28-T native GUI resize/geometry and display disconnect](research/R28-T.md) is bounded lab verified: distinct 9,437-byte static Inventory Tally v4, bounded centered geometry, advisory minimum hints, preserved state through shrink/restore and real Xorg disconnects, exact installed native MCP build/repair/save. 145 milestone groups (30 native/author, 30 actual X11, 10 synthetic peer, 28 mouse and 47 keyboard compatibility) plus 1,570 prior passing groups; frozen release untouched. [R28-U native transport admission](research/R28-U.md) is partially lab verified: distinct 9,725-byte static Inventory Tally v5, pre-connect cookie framing, connected blocking stream descriptor checks, exact socket pathname length and native installed MCP build/repair/save. 164 supported passing groups plus 1,715 prior passing groups; actual filesystem-path Xorg and Unix-path peer gates BLOCKED by AF_UNIX socket creation EPERM (0 local groups, not counted). Frozen release untouched. R28-U local-path acceptance remains pending on a capable authorized host. [R28-V native display liveness/deadlines and cancellation](research/R28-V.md) is independently bounded lab verified: distinct 11,405-byte static Inventory Tally v6, fixed absolute monotonic I/O/startup/map/draw deadlines, periodic X11 GetInputFocus heartbeat, native SIGINT/SIGTERM exit, exact installed MCP build/repair/save. 197 supported groups (25 timed fault, 8 actual Xorg liveness, 164 author/compatibility) plus 1,879 prior passing groups; R28-U local filesystem gate stays BLOCKED. Frozen release unchanged. [R28-W bounded explicit export sink semantics](research/R28-W.md) is independently bounded lab verified: distinct 12,349-byte static Inventory Tally v7, bounded pipe splice and connected stream send, unchanged borrowed flags, explicit zero-failure retry and partial-progress latch policy. 221 supported groups (37 native/author, 167 display/compatibility, 17 export/progress) plus 2,076 prior passing groups replayed byte-exact; 2,297 cumulative passing groups; 841 native helper input pairs within one test group. Actual kernel short transfer not induced; direct regular file/device output refused by contract; R28-U external filesystem gate remains BLOCKED. Frozen release unchanged. [R28-X native application workflow acceptance](research/R28-X.md) is independently bounded lab verified: new 1,693-byte direct-native Inventory Snapshot Summary, exact installed authoring through both pinned catalog generations, actual private Xorg v7 direct kernel-pipe composition with new schema summary and frozen CSV Profile, 12 additional real IPv4/IPv6 TCP/FIFO output groups, 23-gate local ledger. 290 supported groups (255 native/author, 7 actual workflow, 12 additional sink, 16 audit) plus 2,297 prior passing groups freshly replayed byte-exact; 2,587 cumulative passing groups. Consumer success alone cannot certify producer success; no native supervisor yet. R28-U actual filesystem display gate remains BLOCKED; physical/accessibility, hosted, dependency and production gates remain open; frozen release unchanged. [R28-Y sealed native workflow supervision](research/R28-Y.md) is independently bounded lab verified: 19,661-byte static literal native supervisor embedding three exact unchanged apps, sealed memfd execveat, fixed summary/profile selectors, descriptor isolation, both raw child status zero admission, bounded report pipe/FIFO transfer and native deadline/cancellation/kill/reap. 73 supported passing groups (18 native/author, 26 supervisor, 23 usage/fault, 6 actual Xorg) plus 2,587 prior passing groups freshly replayed byte-exact; 2,660 cumulative passing groups. No arbitrary launcher or durable file consumer, no observed kernel positive short transfer; external gates remain open. Frozen release unchanged. [R28-Z native report publication and explicit output authority](research/R28-Z.md) is independently bounded lab verified: 21,293-byte static literal native publisher embedding three unchanged approved apps, both-child status admission, explicit directory fd4, anonymous O_TMPFILE stage, atomic no-replace linkat, file/directory sync and exact-byte resync. 93 supported groups (18 native/author, 36 publication/recovery, 32 usage/fault, 6 actual Xorg) plus 2,660 prior groups freshly replayed byte-exact after one frozen Xorg redraw timeout; 2,753 cumulative passing groups. Actual pre/post-link SIGSYS crash and resync observed, no physical power-loss or provenance claim. External gates remain open; frozen release unchanged. Next R28-AA native report provenance/admission receipt and acceptance ledger feasibility. [R28-AA native report admission receipts](research/R28-AA.md) is independently bounded lab verified: distinct 22,853-byte literal-native publisher and 2,053-byte native inspector; one atomic canonical receipt with approved embedded image identities, both raw zero wait statuses, exact length and frozen SDK SHA-256 of report; validated exact-byte resync and independent extraction. 150 new supported groups (28 native/author, 37 publication/recovery, 32 usage/fault, 6 actual Xorg, 47 inspection) plus 2,753 prior groups (2,903 cumulative). Unkeyed local integrity metadata is not authenticated attestation; acceptance ledger feasibility only, external gates open, frozen release unchanged. Next R28-AB consolidate bounded acceptance and owner-run external evidence protocol. [R28-AB acceptance consolidation and owner protocol](research/R28-AB.md) is bounded lab verified: 27 gate dispositions (12 lab verified, 4 partial, 4 blocked, 5 open, 1 deferred, 1 not started); preserves inherited dispositions. Explicit external packet challenge/manifest/intake, non-promoting strict status 3, exact pinned native physical receipt collector and actual native descriptor bridge tested against synthetic X11. 90 new supported groups (87 audit/intake, 3 actual native collector bridge) plus 2,903 prior groups (2,993 cumulative). No additional runtime or release archive; physical preflight BLOCKED, external evidence and independent review required. Next R28-AC first authorized external evidence intake; do not treat synthetic or self-attested records as release acceptance. [R28-AC current-host external gate recheck](research/R28-AC.md) is **BLOCKED, partial diagnostic only**: ordinary and private AF_UNIX EPERM, exact current Codex discovery with read-only thread blocked, physical Ubuntu target unavailable, 956/957 installed RECORD verified. Newly observed certifi CA member is a symlink resolving to the exact same inode and bytes as the system CA bundle; independent wheel and authorization unverified, no modification. R28-AB 90 new-only groups reproduced byte-exact, 8 diagnostic checks, no new acceptance groups and no gate promoted. Total supported remains 2,993, DBES production NOT_ACCEPTED. R28-AC awaits owner-authorized external evidence; no substitute milestone. [R28-AC-FIX external collector correction](research/R28-AC-FIX.md) is bounded cloud-verified: actual xauth whitespace bug corrected without changing frozen R28-AB/AA; normalized unique cookie parsing, stage-specific and report-mismatch diagnostics. 26 correction groups (21 parser/diagnostic, 5 actual private Xorg), prior R28-AC diagnostic and R28-AB new-only replay reproduced exactly. Mouse and keyboard-only expected native receipts passed in private Xorg; deliberately mismatched aggregate retained as integrity-valid but FAIL. Owner-reported physical GUI and partial receipt not independently verified; external acceptance remains BLOCKED. No new acceptance gate or production release; previously supported count 2,993. [R28-AD controlled export progress](research/R28-AD.md) is bounded cloud verified: six real FIFO/IPv4/IPv6 backpressure groups on exact frozen v7 and ten test-only literal-native split/partial-prefix groups. Real 7-byte kernel prefix followed by restrictive continuation denial proves the partial latch across retries/reset/resize. Natural short return from an unmodified 21-byte request remains unobserved; no new external acceptance gate, frozen release unchanged, 2,993 acceptance baseline unchanged. [R28-AE fail-closed receipt sessions](research/R28-AE.md) is bounded cloud verified: new literal-native strict-v8 (12,365 B), receipt-v2 (22,853 B), inspect-v2 (2,053 B). Reproduced frozen v1 empty receipt after failed export; separate v2 permanently latches any terminal export failure, returns nonzero on normal close and refuses publication. 39 candidate groups (21 sink/admission/inspection, 4 actual private Xorg, 14 installed native MCP author), distinct probe domain and v1/v2 mutual rejection. All frozen releases remain unchanged; no new external gate, natural unmodified short transfer unobserved, 2,993 acceptance baseline unchanged. [R28-AF native report-semantic verification](research/R28-AF.md) is bounded cloud verified: distinct literal-native receipt-v3 (25,093 B) and inspect-v3 (4,293 B) share canonical grammar and summary/profile feasibility gates at publication, resync and inspection. 36 candidate groups (22 semantic/admission, 4 actual private Xorg, 10 installed native author), including 116 actual consumer reports, 405 exhaustive extrema tuples, 384 profile field mutations and a separate zero-exit impossible-report probe. V3 checks feasibility, not authenticated provenance; frozen v1/v2 and external dispositions unchanged, acceptance baseline 2,993. [R28-AG native receipt replay and source binding](research/R28-AG.md) is bounded cloud verified: new 5,125-byte literal native receipt-replay validator with explicit fd3 CSV and stdin v3 receipt, recomputed report metrics and 128-byte content binding record. 23 candidate groups (14 replay/descriptor including 96 actual consumer reports, 3 actual private Xorg independent capture/comparison, 6 installed author). Exact CSV hashes distinguish aggregate collisions; no same-session capture or authenticated provenance claim. Frozen release and 2,993 acceptance baseline unchanged; no external gate promoted. [R28-AH native same-session source capture](research/R28-AH.md) is bounded cloud verified: 24,965-byte literal native supervisor captures actual strict-v8 stdout, seals and rewinds identical captured source for exact consumer, requires both child statuses zero, independently verifies v3 receipt/replay metrics, outputs one bounded PZWSES01 bundle. 33 candidate groups (23 capture/fault, 4 actual private Xorg, 6 installed native author); both modes at 3,120 rows and 3,121 rejection, actual partial output cancellation. Unkeyed pipe bundle not durable or authenticated; frozen releases and 2,993 acceptance baseline unchanged, no external gate promoted. Physical, hosted and production gates remain open; final C comparisons deferred.

**Current OS checkpoint** · [R43-U](research/R43-U.md) supports 95 background operations plus one interactive request when memory and both devices allow it. In the expansion lab, **E** admits a matched pair of blank disks. Repeat once with the same geometry. A single expansion loss makes the volume read-only during repair. A replacement becomes writable after verification. Retain the signed boot disk, device images and TPM state. These are QEMU TCG results. Physical hardware, KVM endurance and production qualification remain open.

<p align="center">
  <img src="brand/development-progress.svg" width="760" alt="Core and SDK 1.1 each passed seven bounded lab gates. Expanded SDK passed 14 of 14 revised bounded gates (100%). Original broader profile was 12/14. Active catalog contains 184 records and 18 apps. OS 3 of 12 gates passed through protected resident memory in a VM. Three other percentages are historical estimates." />
</p>

[R30-R English and Bengali visual editing](research/R30-R.md) adds native record 289 and upgrades the [input window](r30r/preview.png). The [lab kit](r30r/) contains 170 records and 15 applications. [The audit](r30r/audit/AUDIT.md) covers all 170 records and identifies 55 selected or embedded directly by packaged applications. Verified on private Xorg with GTK simple input, Xlib local XIM, pointer selection, visual arrows and Tk clipboard exchange. **12/14 bounded gates remain accepted.** Real XWayland, broader native shaping and desktop input services remain open.

[R30-Q native English and Bengali input](research/R30-Q.md) adds catalog ID 288, a scalar-index CLI and a [GTK desktop client](r30q/preview.png). The [lab kit](r30q/) contains 169 records and 15 applications. All 13 earlier programs rebuilt byte-for-byte. The private Xorg tests passed with US English and Bangla (India) keyboard layouts. Expanded SDK acceptance remains **12/14**. XWayland and broader text interoperability remain open.

[R30-P native preedit cursor adapter](r30p/) converts GTK character positions to validated UTF-8 byte offsets. The standalone callable passed 8,326 differential comparisons and 94 live GTK signals. Expanded SDK remains at 12/14 bounded gates.

[R30-O independent acceptance replay](research/R30-O.md): all 168 catalog payloads individually selected and natively inspected, 168 corrupt selection digests refused, all 13 packaged native applications exercised across 12 fresh suites, six exact PNGs and live GTK-to-native composition regression. **Expanded SDK remains 12/14 (85.7%); XWayland and broader English/Bengali desktop interoperability remain open.** No new runtime or production/OS promotion.

[R30-L through N](research/R30-L-N.md) passed the database, worker pool and multimedia lab gates. The [integrated lab kit](r30next/) contains 168 records and 13 tested applications. Native Wayland surfaces and English/Bengali composition passed their checks. XWayland and broader text interoperability remain open.

[R30-G through K](research/R30-G-K.md) passed five bounded profiles covering animation, raster effects, core utilities, private file snapshots and IPv4 client protocols. [Five native applications](r30gk/) exercise the extended SDK. The catalog reached 152 records.

[R30-F responsive controls](research/R30-F.md) passed the bounded Xorg and AT-SPI lab. The [Preferences window](r30f/preview.png) retains focus on [resize](r30f/compact.png) and exposes checkbox actions and state changes to libatspi. The candidate grew to 130 records.

[R30-E native navigation](research/R30-E.md) passed the bounded Xorg gate for dropdown, menu, scroll view, list, table, modal and tabs. The [window](r30e/preview.png) uses three new reusable entries. The E checkpoint held 127 records.

[R30-D-D integrated native controls](research/R30-D-D.md) passed the R30-D widget gate in the Xorg lab. The [captured application](r30dd/preview.png) combines bilingual editing, live controls and charts. The D-D checkpoint held 124 records.

[R30-D-C native forms](research/R30-D-C.md) adds English/Bengali labels, keyboard routing, focus traversal and shared palettes. A native Xorg form exercises mixed text entry and two actions. The D-C checkpoint held 122 records.

[R30-D-B interactive bar and line charts](research/R30-D-B.md) adds native selection and painting, with keyboard and pointer tests on Xorg. The D-B checkpoint held 118 records.

**DBES Core: 100% of seven frozen Linux x86-64 lab gates at R25-G. SDK 1.1: 100% of seven bounded lab gates at R26-G. Expanded SDK: 14/14 of the owner-revised bounded Xorg English/Bengali gates (100% by count, not effort). The original broader profile remains historically 12/14; XWayland/IBus deferred.** The three non-OS estimates remain historical engineering estimates at R24-C (25 December 2026), not acceptance-test completion percentages. This is not full DBES completion. The OS has passed [11/12 gates](os31/ARCHITECTURE.md) through protected memory, interrupt control, isolated preemptive Ring 3 tasks, trusted native IPC a bounded native device fabric, transactional filesystem, isolated network service, native bilingual desktop and bounded application ABI/SDK execution in a VM. R31-L completes the bounded VM release portion of OS-12; R31-M additionally verifies native GPT/FAT provisioning of an explicitly claimed 64 MiB destination, but the original final gate also requires physical hardware and broader security qualification. R31-N additionally qualifies signed release and key lifecycle for the two frozen releases, but a trusted monotonic anchor, authenticated boot chain, unrestricted future releases and hardware/security qualification remain open. Therefore the full ledger remains 11/12; no production-complete claim. See the [roadmap](ROADMAP.md) and [verified checkpoint](RESEARCH-STATE.md) for actual acceptance evidence.

**Main-goal priority:** [DBES Core 100% acceptance roadmap](research/CORE-PLAN.md). All seven measurable Core gates R25-A–R25-G are lab verified. [R26-A SDK stable catalog handoff](research/R26-A.md), [R26-B native SDK services](research/R26-B.md) and [R26-C storage/network integration](research/R26-C.md) lab verified; [R27-A model-neutral AI authoring integration](research/R27-A.md) lab verified; [R24-D independent GUI](research/R24-D.md) lab verified; [R28-A production distribution candidate](research/R28-A.md) lab verified; [R28-B native release admission and guarded deployment](research/R28-B.md) lab verified; [R28-C authenticated activation and Core admission](research/R28-C.md) lab verified; [R28-D host gateway and dependency acceptance](research/R28-D.md) lab verified with recorded dependency blocker; R28-E [actual RC2 functional and failure/recovery acceptance](research/R28-E.md) freshly verified in the `project-zero-dev` VM (117 package/SDK checks including all 9 MCP checks, 16 lifecycle, 225 recovery; clean 0-issue dependency inventory); R29-A [Ed25519 public-key release/transition authority](research/R29-A.md) lab verified (57,520 B native manager, pinned public lab test key, 23 artifact/ELF/oracle + 16 lifecycle + 201 recovery checks; legacy HMAC states/managers fail closed); R29-B [root-signed keyring, rotation and revocation authority](research/R29-B.md) lab verified (65,712 B native manager, embedded public lab root key, 288-byte `PZDBKR01` keyrings and 216-byte `PZDBAC04` states, 33 artifact/ELF/oracle + 27 lifecycle + 343 recovery checks). R29-C [external anchored root-signed keyring freshness authority](research/R29-C.md) lab verified (69,808 B native manager, separate FD4 anchor directory with root-signed monotonic `PZDBAN01` anchor, 304-byte `PZDBKR02` keyrings and 216-byte `PZDBAC05` states, 43 artifact/ELF/oracle + 27 lifecycle + 475 recovery checks; standalone keyring or anchor rollback and pending anchor recovery verified, coordinated rollback of both directories remains outside local scope). R29-D [state-bound external monotonic anchor](research/R29-D.md) lab verified (69,808 B native manager, FD4 root-signed `PZDBAN02` anchor binding keyring and state generation/SHA-256, 304-byte `PZDBKR03` keyrings and 216-byte `PZDBAC06` states, 51 artifact/ELF/oracle + 27 lifecycle + 605 recovery checks with 24 probe marks; keyring-only, anchor-only and state-only rollback detected, state-bound pending anchor recovery/finalization verified, coordinated rollback of both directories remains outside local scope). Hosted provider and physical/desktop acceptance remain open; R23 installer variants remain frozen unless a concrete blocker requires them. Prioritize functional DBES acceptance; defer new C performance comparisons and optimization until that acceptance is complete.

**[R29-D state-bound external monotonic anchor](research/R29-D.md) · [Reproduce](r29d/)**

**[R29-C external anchored root-signed keyring freshness](research/R29-C.md) · [Reproduce](r29c/)**

**[R29-B root-signed keyring, rotation and revocation](research/R29-B.md) · [Reproduce](r29b/)**

Literal x86-64 dynamically linked native manager `dbes-transition-keyring` (65,712 B, SHA-256 `6067747b80f98557d9d7527976591258bd30f4cff319dcdcbe9bda2b82ed6e69`; hex 197,136 B, SHA-256 `64905f0090a9a55a988afe2225d69e10979c248033af93451220b61036241db2`), direct `NEEDED libsodium.so.23` only, embedded public Ed25519 laboratory root key, 288-byte root-signed `PZDBKR01` keyrings with four fixed key slots and 216-byte release-key-signed `PZDBAC04` states. 403 checks passed: 33 artifact/ELF/oracle, 27 root-signed lifecycle and 343 v4 failure/recovery checks covering trusted bootstrap, additive rotation, sticky revocation, all-revoked fail-closed, all request/state byte mutations, signed semantic negatives, metadata faults, pending residue safety, 30 real SIGKILL checkpoints with contention checks, syscall denials, corrupt tree handling, legacy/old-manager rejection and sealed active Core admission under Landlock read confinement. Production key custody/provisioning, online revocation freshness, external monotonic state, independent wheel hash/vulnerability/legal attestation, physical/hosted/accessibility and final C comparison remain open; no private key or production credential embedded.

**[R29-A Ed25519 public-key release/transition authority](research/R29-A.md) · [Reproduce](r29a/)**

Literal x86-64 dynamically linked native manager `dbes-transition-pk` (57,520 B, SHA-256 `779c54beaded0593bfc9aedf6a1ada8accc47bd819db7d714f8d2d10d9bfc286`; hex 172,560 B, SHA-256 `5f19804fb98f3d35df27b792e830f91603a36ddb0f536421be36dd8b64b7bd40`), direct `NEEDED libsodium.so.23` only, pinned public Ed25519 laboratory test key, 208-byte `PZDBAC03` records. 240 checks passed: 23 artifact/ELF/oracle, 16 signed lifecycle and 201 signed recovery checks (all request/state byte mutations, signed semantic negatives, old-magic and legacy 120/176-byte state rejection, old-manager fail-closed on v3, FD4 non-authority, pending residue safety, 18 real SIGKILL probes/lock contention, syscall denials, corrupt tree handling and sealed active Core admission under Landlock read confinement). Production key custody/rotation/revocation, external monotonic state, independent wheel hash/vulnerability/legal attestation, physical/hosted/desktop/accessibility and final C comparison remain open; no private key or production credential embedded.

**[R28-D native host gateway and security acceptance](research/R28-D.md) · [Reproduce](r28d/)**

Fixed concrete host executable identity gap: 5,913 B static literal native sealed gateway for exact Core/SDK/receiver, hardened optional CLI/MCP transport preserving all eight tools. 71 security/compatibility groups passed (legacy substitution reproduced, before-read refusal, post-seal execution, actual MCP and native chroot). Inventory: 22 native ELFs/220,495 B, 29 MCP distributions/47 edges/33 license references; 956 of 957 hashed RECORD files match, one certifi CA bundle discrepancy blocks clean dependency acceptance. Previous lifecycle replay matched. Original archive unchanged; hardened overlay explicit. Production signing, clean dependencies, two-release rollback and physical/hosted/accessibility remain open; no C benchmark.

**[R28-C authenticated activation and Core admission](research/R28-C.md) · [Reproduce](r28c/)**

Native authenticated activation/rollback and sealed Core admission for the exact R28-A/R28-B candidate: 27,584 B static literal machine-code ELF; independent sealed lab HMAC authority, parent/target identity and next generation checks, atomic fsynced state, native active Core version/catalog/build/inspect, rollback to inactive even with missing/corrupt target. 421 case groups passed, including 240 record byte mutations, 89 installed-file mutations, actual SIGKILL/syscall refusals and sealed chroot execution; R28-B full replay matched. Symmetric lab trust only; public-key production signing, two-version rollback, external monotonic trust and physical/hosted/accessibility remain open. No C benchmark.

**[R28-B native candidate admission and deployment](research/R28-B.md) · [Reproduce](r28b/)**

Native admission/deployment and guarded recovery for the exact unchanged R28-A candidate: two static literal machine-code ELFs (76,724 B + 25,216 B), pinned compressed/expanded SHA-256, sealed native decoder, strict 89-file/28-directory verification, private FD3 stage/publish and identity-guarded retain/restore. 175 case groups passed, including all file mutations, actual SIGKILL and syscall-denial checks, and native-published Core/app execution in isolated chroot. Production signing, activation/rollback, physical/hosted/accessibility/durability remain open; no C benchmark.

**[R28-A DBES release candidate distribution](research/R28-A.md) · [Distribution](r28a/dist/)**

Coherent Project Zero DBES 1.0.0-rc.1-lab x86-64 candidate: 119,996 B deterministic USTAR/gzip archive, 89 files / 514,761 installed file bytes, 18 native ELF files totaling 85,058 B (separate from host/data/docs). Exact frozen Core/SDK, static store/local exchange/raw SDK, optional host adapters and independently reviewed apps with manifest mode/hash/provenance/license, upstream license texts, and strict external verifier. 175 case groups passed including clean extraction, actual native chroot builds/storage/network/apps, direct CLI/MCP and real authenticated Xorg GUI. Production signing/admission/activation, physical/hosted/accessibility/durability gates remain open. No C benchmark.

**[R24-D independent native GUI](research/R24-D.md) · [Reproduce](r24d/)**

Inventory Tally v2 (5,261 B static ELF, raw X11) reuses exact R26-B read_some/write_all via the native selector. Three independent counters, +/- and Shift bulk step with zero/max saturation, reset, explicit CSV export, close and redraw. Actual authenticated loopback-only Xorg dummy display and XTest clicks in private network namespace, native app in no-library/no-procfs chroot. Real v1 reset defect observed before explicit native one-byte repair and inverse through R27-A MCP build/save. 58 case groups passed; actual screenshot retained. Native Unix connection positive acceptance, window-manager/accessibility, physical Ubuntu and hosted provider acceptance remain open; no C benchmark.

![Actual native Inventory Tally GUI on Xorg dummy display](r24d/run/screenshot.png)

**[R27-A model-neutral native authoring integration](research/R27-A.md) · [Reproduce](r27a/)**

PZ-AUTHOR/1 exposes the unchanged native SDK/Core via a model-neutral direct CLI (standard library only) and actual MCP SDK 1.29.0 stdio extension preserving all three R24-B tools. Contract returns exact pinned catalog bytes and wire metadata; native build, strict inspect, explicit digest-bound patch/inverse and non-executable no-replace save verified. New ByteTally v1/v2 (685 B each) uses R26-B I/O; real CR/LF defect observed before repair, repaired against independent byte-count oracle. 101 case groups passed. Hosted provider and desktop compatibility remain unverified; no new C benchmark.

**[R26-C native SDK storage/network integration](research/R26-C.md) · [Reproduce](r26c/)**

Native NoteMirror (2,551 B ELF) uses R26-B read/write/pread through the unchanged selector and exact R23-A store-get, local-exchange v1.0/v1.1 and store-commit. Real historical/latest object transfer, receipt length/FNV/byte verification, destination commit and exact-generation readback; explicit trusted paths, private child memfds, closed extra descriptors, checked child exits. 108 case groups passed including both package versions, actual binary/empty data, corrupt image, child failure, generation conflict and a simultaneous destination generation race. No cross-family atomicity or new C benchmark.

**[R26-B native SDK file and event services](research/R26-B.md) · [Reproduce](r26b/)**

Six literal native SysV components (969 B total) extend the pinned R26-A catalog to 11 entries: bounded read/write/pread/pwrite, monotonic time and absolute-deadline fd wait. NativeRelay and independent probe (4,096 B ELF each) build byte-identically via the unchanged selector, pass strict Core inspection/representation, and exercise actual inherited file/pipe I/O, EOF/range/timeout/error handling, partial write and EINTR behavior. 150 case groups passed. No new C benchmark; storage/network integration remains next.

**[R26-A native SDK stable catalog handoff](research/R26-A.md) · [Reproduce](r26a/)**

7,037-byte static native pz-sdk accepts independently digest-pinned external PZCAT01/PZSDK01 catalog and requests, verifies target/ABI/size/alignment/class/digest, native link and strict inspect. All 16 R23-A artifacts inventoried; actual ExportQuery reuses R23-A resolver/SHA and writer for two SDK image versions. New add64 ID 77 selected without selector rebuild. 356 case groups including exact 64-entry/1 MiB catalog, 32 components/256 relocations/1 MiB ELF; isolated caller and unchanged Core compatibility. No new C benchmark; full SDK still open.

**[R25-G integrated Core acceptance — Core 1.0.0-lab](research/R25-G.md) · [Native toolset](r25g/)**

Core 1.0.0-lab: 27,264-byte self-contained native pz-core dispatches all seven frozen tools and integrates representation decode → native authoring flow. New StreamDigest CLI v1 empty-input defect repaired through native digest-bound patch and exact inverse; v2 verified 0..65,536 B. 182 integrated case groups, all eight native executables rebuilt byte-identical, no-library/no-procfs isolated acceptance. Core gate 7/7 (100% of bounded acceptance), not full DBES. No new C comparison or performance benchmark.

**[R25-F native instruction-aware lossless representation](research/R25-F.md) · [Reproduce](r25f/)**

3,586-byte static native pz-repr (PZIRP01) encodes/decodes exact bytes with 54 fixed instruction byte forms, literal and zero-run records, native SHA-256, 1 MiB expanded bound. 1,046 case groups including exact 4,194,352-byte wire, real native decoded authoring flow and isolated reviewed execution. Workflow representation 25,225→18,365 B; some inputs expand. No semantic instruction inference, hosted token claim or new C benchmark. Core gate 6/7.

**[R25-E native component catalog and authoring orchestration](research/R25-E.md) · [Reproduce](r25e/)**

10,344-byte static native pz-flow (PZFLOW1) selects digest-pinned SHA-256 and write32 ABI v1 components, constructs explicit layout, and runs four exact embedded native tools via sealed memfd: linker, inspector, patcher and receiver. Actual two-component app upgrade/rollback and independent receiver output match in isolation. 950 case groups, 270 retained matched launches; native 44.65% smaller than optimized C, faster in two of six wall median cells. Core gate 5/7. Further C comparisons and optimization deferred until DBES functional acceptance.

**[R25-D digest-bound native binary maintenance](research/R25-D.md) · [Reproduce](r25d/)**

1,925-byte static native pz-patch (PZPAT01) applies up to 256 explicit edits with exact native before/after SHA-256, 1 MiB bounds, no implicit modification or execution. ByteAudit and BSS-message revisions and exact rollback passed isolated execution and R25-C inspection. 1,132 case groups, 270 matched launches; C -O0/-O3 14,504 B each, native 86.73% smaller, faster in five of six optimized-C wall median cells. Integrity not authenticity; Core gate 4/7.

**[R25-C native binary inspection and diagnostics](research/R25-C.md) · [Reproduce](r25c/)**

1,784-byte static native pz-inspect strictly verifies canonical R25-A/B ELF headers, RX/R/RW/NX, bounds, entry, zero gaps and optional explicit REL32/ABS64 evidence including BSS targets; versioned 80-byte diagnostic report. 1,324 case groups, 270 matched launches, actual no-library/no-procfs isolated inspector, no input execution. C -O0/-O3 14,512/14,496 B; native 87.69% smaller than optimized C and faster in measured medians. Structural/evidence checks not safety or provenance; Core gate 3/7.

**[R25-B generalized native segment layout and BSS](research/R25-B.md) · [Reproduce](r25b/)**

1,625-byte static native pz-link2 (PZLAY02) builds deterministic page-separated RX/R/RW ELF, NX stack and real trailing BSS with explicit cross-segment REL32/ABS64. Four positive and four actual SIGSEGV permission fixtures ran in isolated no-library/no-procfs chroots; exact reusable SHA-256 executes with R input/RW BSS and actual MCP save. 1,118 groups, 270 matched launches; C -O0/-O3 14,504 B, native 88.80% smaller and faster in measured medians. Core gate 2/7; bounded trailing-BSS profile.

**[R25-A native multi-component layout and relocation](research/R25-A.md) · [Reproduce](r25a/)**

1,221-byte static native pz-link builds deterministic Linux x86-64 ELF from explicit opaque byte components, alignments and REL32/ABS64 relocation records (32 components, 256 relocations, 1 MiB ELF). Reused exact R23-A SHA-256 component with new caller and actual MCP save; three fixtures ran isolated. 735 case groups, 270 matched launches; C -O0/-O3 14,504 B, native 91.58% smaller and faster in measured medians. Single RX segment only; Core gate 1/7.

**[R24-C independent persistent NoteVault](research/R24-C.md) · [Reproduce](r24c/)**

New NoteVault versioned persistent CLI from actual MCP-saved native records. v1/v2 1,200/1,265 B + four unchanged native R23-A SDK tools (7,336 B); v2+SDK 8,601 B vs equivalent C+SDK 21,888 B. 394 v1 groups before v2 acceptance; 1,086 final groups include exact journal/history, deletion upgrade, actual partial-write SIGXFSZ and lock-wait SIGKILL recovery, 256 generations, concurrent conflict and actual isolated SDK execution. 360 matched launches; native faster in measured medians. Physical power loss, hosted model and production unverified.

**[R24-B actual MCP integration and ByteAudit](research/R24-B.md) · [Reproduce](r24b/)**

Actual MCP 1.29.0 SDK client/server stdio initialization, tool discovery, native validation and explicit digest-checked save via pinned R24-A receiver. New ByteAudit v1/v2 (657/715 B); 368 v1 groups before CR-count maintenance, 730 final groups, 360 matched app launches and 44 protocol operations. v2 95.07% smaller than optimized C (14,496 B); small-input faster, large-input slower than C -O3. No hosted model/desktop client or production claim.

**[R24-A native AI authoring and LogCount](research/R24-A.md) · [Reproduce](r24a/)**

1,526-byte static native PZ-BGF/1 receiver; genuinely new LogCount v1/v2 (806/877 B) from assistant-authored literal machine bytes and explicit layout fixups. 858 case groups passed, including real no-procfs/no-library network-isolated chroot decode and execution; 360 matched timed launches. v2 is 93.95% smaller than stripped optimized C (14,496 B), faster in all measured median cells. External host adapter only frames JSON; no provider token/client integration or production claim. Next: R24-B actual client integration and independent application.

**[R23-K-X procfs-independent guarded signed install](research/R23-K-X.md) · [Reproduce](r23kx/)**

93,048-byte static guarded native install coordinator integrates exact KV/KW retaining KJ journal/generation/two-ACK protocol. No-procfs chroot signed first/replacement and recovery pass with inherited signature libraries; KJ refuses. 2,544 new case groups/checks, 10,744 prior (13,288 cumulative). 160 matched launches; KJ/KX/C -O0/-O3 sizes 79,772/93,048/108,968/104,872 B; first KJ 18.016/16.916, KX 18.191/18.174, C -O0 20.183/17.752, C -O3 24.764/19.455 ms. Outer fchdir retained; downstream launcher, signature dependencies, trusted namespace and production gates open.

**[R23-K-W procfs-independent native lifecycle verification](research/R23-K-W.md) · [Reproduce](r23kw/)**

22,915-byte static native lifecycle coordinator retains KD canonical state/lock/status/activate/recover/rollback policy, exact signed B/C tool checks, separately sealed KT held FD3 verification without cwd/procfs. Actual no-procfs/no-library chroot full lifecycle passes on genuine KV-created stages, KD activation refuses. 2,090 new milestone groups/assertions plus 5,237 separate replay assertions; prior 8,654 (10,744 cumulative excluding replay). 480 matched launches; KD/KW/C -O0/-O3 sizes 16,253/22,915/43,472/35,272 B. Replacement KD 3.106/3.482, KW 3.066/3.409, C -O0 3.840/3.951, C -O3 4.434/4.430 ms. Trusted namespace, KT second-name-open, downstream launch migration, upstream signature dependencies and production gates open.

**[R23-K-V procfs-independent synchronized native staging](research/R23-K-V.md) · [Reproduce](r23kv/)**

61,816-byte static native synchronized private-stage coordinator replaces KH with exact KU in the KI transaction protocol; frozen signed tools unchanged, compatible marker/lock/recovery, 33 files and eight child directories synchronized before no-replace transfer. Actual no-procfs chroot create/recover passes with inherited signature libraries; KI create refuses. 2,619 new case groups/assertions, 6,035 prior (8,654 total). 480 matched launches; KI/KV/C -O0/-O3 sizes 55,202/61,816/76,264/76,264 B. Healthy KI 13.576/13.641, KV 13.320/15.794, C -O0 13.987/13.645, C -O3 14.390/13.894 ms; mixed healthy speed. Trusted stable namespace, KT second-name-open, downstream procfs, signature dependencies and production gates remain.

**[R23-K-U procfs-independent native private stage](research/R23-K-U.md) · [Reproduce](r23ku/)**

53,123-byte static native private-stage coordinator uses a separately sealed KT verifier with held FD3; exact signed 33-file stage and installed B/C tools unchanged. Actual no-procfs chroot succeeds with inherited signature libraries; frozen KH refuses. 578 KU case groups, 7 syscall checks, 5,450 prior checks (6,035 total). 320 matched launches; KH/KU/C -O0/-O3 sizes 46,509/53,123/68,080/68,064 B. Healthy KH 12.414/12.620, KU 13.505/12.707, C -O0 16.445/15.498, C -O3 13.724/14.359 ms. Trusted stable namespace and KT second-name-open limitation remain; downstream lifecycle, sync, signature dependencies and production gates open.

**[R23-K-T native FD-based profile verification](research/R23-K-T.md) · [Reproduce](r23kt/)**

6,605-byte static FD-native profile verifier (31 files/7 directories), openat2 confinement and exact identity/metadata/hash/EOF with post-name/directory rechecks; actual minimal chroot without procfs passes while frozen R23-B refuses. 483 KT case groups, 7 syscall checks, 4,960 prior checks (5,450 total). 480 matched launches; B/native/C -O0/-O3 sizes 4,877/6,605/18,736/14,640 B. Healthy native 2.786/2.442, B 2.862/2.547, C -O0 5.555/6.659, C -O3 3.727/2.846 ms. Standalone only; stable trusted namespace required, second name-open lacks R23-B atomic O_PATH reopen property. Lifecycle integration, inherited signature dependencies and production gates open.

**[R23-K-S native deployment distribution 1.0.0](research/R23-K-S.md) · [Distribution](r23ks/dist/)**

39,791-byte static native deployment facade and 180,030-byte reproducible outer distribution (13 files/5 directories), unchanged KP archive, 10 pinned KQ/KR commands plus 6 native local version/report/guard operations. 288 KS case groups, 7 syscall checks, 4,665 prior checks (4,960 total). 480 matched launches; native/C -O0/-O3 sizes 39,791/47,704/47,408 B. Actual minimal user-namespace chroot deployment and published verifier passed without libraries or procfs. Downstream signed SDK needs inherited loader/libc/libsodium (2,596,384 B) and procfs; all 11 SDK commands passed with explicit provisioning. No physical/production claims.

**[R23-K-R native interrupted kit installation recovery](research/R23-K-R.md) · [Reproduce](r23kr/)**

9,100-byte static native residue inventory and explicit identity-guarded retention/restoration: 5 fixed names, 3 retained slots, all 15 member hashes, exact/absent/unverified/unsafe observations, no-replace transfer, parent fsync, no deletion or publication. 224 KR case groups, 8 syscall checks, 4,433 prior checks (4,665 total). 360 matched launches; native/C -O0/-O3 sizes 9,100/18,880/18,816 B. Inventory native 12.135/9.051, C -O0 30.743/26.332, C -O3 11.211/9.339 ms; optimized C restore faster in both repeats. Physical and production gates open.

**[R23-K-Q native lifecycle kit staging and publication](research/R23-K-Q.md) · [Reproduce](r23kq/)**

26,273-byte static native exact-kit installer: pinned gzip and expanded hash before writes, exclusive private stage, independent sealed installed-kit verification including verifier bytes, synchronized explicit no-replace publication, read-only inspect. 423 KQ case groups, 7 syscall checks, 4,003 prior checks (4,433 total). 360 matched launches against C -O0/-O3; native/C sizes 26,273/31,224/31,216 B. Stage native 16.631/18.002, C -O0 18.792/22.750, C -O3 12.777/13.490 ms; optimized C stage faster, native publish faster in both observed repeats. No automatic promotion/deletion; physical and production gates open.

**[R23-K-P versioned native lifecycle SDK laboratory kit](research/R23-K-P.md) · [Release kit](r23kp/dist/)**

Versioned native lifecycle lab kit 1.0.0: 146,441-byte reproducible gzip USTAR, 15 files/11 directories; exact 312,559-byte KO facade, 6,526-byte static native installed verifier, capability/provenance manifest, exact ABI docs and existing pinned public lab signed fixture. External release archive checksum/descriptor covers every member; native verifies 14 file hashes and self metadata, not self contents. All 11 commands exercised from extracted kit with empty PATH. 171 KP cases (142 verifier three-way, 16 package, 13 packaged-native), 1 seccomp check, 3,831 regressions (4,003 total). 360 launches; healthy verifier native 4.480/4.495, C -O0 10.523/11.002, C -O3 4.920/4.724 ms; native/C sizes 6,526/14,712/14,688 B. External verified extraction, not native transactional installer or production signoff.

**[R23-K-O native unified SDK lifecycle command surface](research/R23-K-O.md) · [Reproduce](r23ko/)**

312,559-byte static native unified lifecycle CLI with 11 explicit commands, 5 unchanged pinned executables (657,477 B combined), identical 173,631 B suffix deduplicated, selected image sealed and execveat same PID. FD3-only authority, exact arity, separate child policies and outputs, no automatic cleanup/promotion. 127 KO cases (80 direct/three-facade, 36 three-facade, 11 sealed-byte probes), 5 seccomp checks, 3,699 regressions (3,831 total). 480 matched launches; mixed inventory direct 4.436/4.836, native facade 5.006/4.664, C -O0 5.695/5.596, C -O3 5.973/5.630 ms; facade sizes 312,559/325,984/325,920 B. C compares dispatcher with identical native payloads. Production/physical gates open.

**[R23-K-N native generation-guarded quarantine restoration](research/R23-K-N.md) · [Reproduce](r23kn/)**

187,676-byte static native restoration under current generation guard, independently validates entire KM-style namespace plus selected retained identity; no-replace transfer to original private stage, parent fsync before acknowledgement. Pair-local read-only inspect; no activation, deletion or automatic retry. 251 KN cases (249 three-way native/C-O0/C-O3, 2 native-only), 2 seccomp authority checks, 3,446 regressions (3,699 total). 360 matched launches; heavy workload native 3.712/3.772, C -O0 3.816/4.438, C -O3 4.153/4.206 ms; executable sizes 187,676/203,152/199,056 B. Physical durability and production gates remain open.

**[R23-K-M native quarantine-aware reconciliation and inventory](research/R23-K-M.md) · [Reproduce](r23km/)**

186,612-byte static native read-only quarantine-aware inventory, ABI v2 alongside unchanged KK v1. Exact retained catalog validation, original-stage/duplicate nonce/current/previous/receipt/future-generation/unknown-state flags; explicit missing and ambiguous evidence; no mutation or promotion. 205 KM cases (204 three-way native/C-O0/C-O3 + 1 v1 compatibility), 1 seccomp read-only check, 3,240 regressions (3,446 total). 360 matched launches; heavy workload native 3.758/4.280, C -O0 4.312/3.917, C -O3 3.749/4.277 ms; executable sizes 186,612/203,136/199,040 B. No universal speed or RSS claim. Production signing and physical durability remain open.

**[R23-K-L native generation-guarded stage quarantine](research/R23-K-L.md) · [Reproduce](r23kl/)**

187,164-byte static native explicit generation-guarded quarantine; complete exact verification, current/previous and every receipt protected, live/ambiguous residue refused, selected root identity retained, no-replace rename to generation-bound destination then parent fsync and acknowledgement. Read-only inspect, no automatic deletion/promotion. 261 KL cases, 1 seccomp guarded-mutation check, 2,978 corrected KK/KJ/KI regressions (3,240 total). 360 matched launches: twelve stages native 3.831/3.746, C -O0 4.191/4.081, C -O3 4.315/4.265 ms. C sizes 203,152/199,056 B, native 187,164 B; no RSS advantage claim. Physical durability/production gates remain open.

**[R23-K-K native installation reconciliation and inventory](research/R23-K-K.md) · [Reproduce](r23kk/)**

185,076-byte static native read-only inventory validates KJ intent/receipt identity and independently compares all 33 frozen stage files and 9 directory nodes; explicit current/previous/referenced/orphan/unresolved, missing and ambiguous states. 362 three-way native/C-O0/C-O3 parity cases (C generation-one correction during KL), 1 seccomp read-only check, 2,615 KJ/KI regressions (2,978 total). Corrected 360 matched fresh launches: twelve stages native 3.248/3.081, C -O0 3.500/3.525, C -O3 3.506/3.454 ms. C binaries 199,040 B each; dynamic dependency footprint 2,220,888 B; no RSS advantage claim. No stage execution, implicit purge/promotion or physical acceptance.

**[R23-K-J native synchronized installation and guarded activation](research/R23-K-J.md) · [Reproduce](r23kj/)**

79,772-byte static native installer embeds exact KI/KD and KB parser; synchronized identity-bound intent and stage receipt, STAGED acknowledgement before independent KD generation CAS, ACTIVE only after journal retirement and parent fsync. Explicit recovery reports observed ACTIVE/NOT_CURRENT/UNIDENTIFIED without promotion. 83 KJ checks, 2,368 signed mutations, 164 KI regressions (2,615 total). 160 matched healthy launches: generation 0 native 15.385/13.304 vs external 55.643/45.705 ms; generation 1 native 15.708/16.560 vs external 50.173/47.899 ms. Retained journals, no automatic purge; physical durability and production gates remain open.

**[R23-K-I native stage synchronization and crash recovery](research/R23-K-I.md) · [Reproduce](r23ki/)**

55,202-byte static native synchronization coordinator embeds exact KH, exclusive parent lock, synchronized 64 B identity marker, 33 file + bottom-up directory sync, no-replace private stage transfer and conservative whole-workspace quarantine recovery. 72 functional, 60 interruption/no-replace, 32 lifecycle/fsync-error, two 2,368-case signed mutations and 2,452 KH regressions (7,352 primary). 240 matched launches: healthy native 11.640/10.580 vs external 53.614/47.185 ms; blocked parent RSS 72 vs 11,768 KiB. Ambiguous/unmarked residue preserved, no automatic purge or active publication; physical power-loss/production gates remain open.

**[R23-K-H native private stage creation](research/R23-K-H.md) · [Reproduce](r23kh/)**

46,509-byte static native stage creator consumes exact KG receipt, independently hashes sealed TAR, dirfd-relative exclusive 31 profile + 2 signed tool files, exact metadata/readback and independent sealed B verifier. Two 2,452-case suites, 87 fault trials, 44 lifecycle/concurrency assertions, 2,733 KG regression cases (7,768 total). 160 matched launches: valid native 11.558/10.820 vs external F 88.062/80.890 ms; blocked parent RSS 72 vs 13,760 KiB. No active publication; ordinary cleanup verified, SIGKILL may leave private residue; no stage durability or production acceptance.

**[R23-K-G native signed admission-to-index orchestration](research/R23-K-G.md) · [Reproduce](r23kg/)**

28,982-byte static coordinator embeds exact 24,176 B E admit/consume, KE decoder and KF reader; sealed intermediates and atomic 1,040 B index + immutable 194,560 B TAR FD, one monotonic 10-second wait budget. Two 2,733-case suites, 29 transport checks, 24 fault trials (12 test-only kills, 4 resumes, 8 production), 1,576 KF + 2,907 KE + 44 admission regressions (10,046 primary cases/trials). 200 matched launches: healthy native 6.604/6.862 vs external 49.709/46.795 ms; settled blocked parent RSS 46 vs 11,564 KiB. Existing E loader/libc/libsodium dependencies retained. No stage writes or production acceptance.

**[R23-K-F native canonical USTAR reader](research/R23-K-F.md) · [Reproduce](r23kf/)**

12,099-byte static native pinned-profile USTAR reader reuses 965 B existing SHA-256; exact 31-entry canonical headers, size/hash, padding/end markers and bounded 194,560 B input. Index emitted only after full validation. Two 1,576-case suites, 29,876 single-bit/stream/guard/I/O assertions, 44 signed-admission/index and 2,907 KE regression cases (35,979 total). 360 matched launches: valid native 1.254/1.224 vs strict Python oracle 35.247/33.403 ms; blocked-input RSS 24 vs 11,236 KiB. Exact profile only; external staging retained, no extraction or production acceptance.

**[R23-K-E native bounded archive decoder](research/R23-K-E.md) · [Reproduce](r23ke/)**

3,533-byte static native bounded single-member GZIP/DEFLATE decoder (stored/fixed/dynamic), 4 MiB compressed/expanded caps, two guard pages, CRC32/ISIZE and exact payload consumption. Frozen 41,012 B archive decoded byte-identically to 194,560 B after unchanged signed E admission. Two 2,907-case suites, 21,008 exhaustive/guard/stream assertions, 11 signed-admission and 1,230 KD regression assertions (28,063 total). 360 matched timed launches: frozen native 2.154/2.041 vs bounded Python 14.537/13.678 vs GNU gzip 2.222/2.168 ms; mixed native-v-gzip results. Blocked-input RSS 16 vs 6,148 vs 600 KiB. External staging retained; no extraction, physical or production acceptance.

**[R23-K-D consolidated native lifecycle CLI](research/R23-K-D.md) · [Reproduce](r23kd/)**

16,253-byte consolidated static native lifecycle CLI replaces 45,681 B combined independent KA/KB/KC distribution (64.42% smaller); all three retained as frozen evidence. Exact KB parser, 7,942 B pinned tool references shared once, four operations with common atomic publisher. Two replay suites 5,237 assertions each plus 1,230 direct native parity/consumer assertions each and 38,558 isolated parser cases. 52 actual KD SIGKILL trials, 720 paired timed launches: mixed wall/CPU results, held-lock RSS 52 KiB both. Selected for footprint and parity, no speed, physical or production acceptance claim.

**[R23-K-C native validated rollback](research/R23-K-C.md) · [Reproduce](r23kc/)**

15,405-byte static literal-byte rollback reuses exact KB parser and 7,942 B pinned tool references. Exclusive CAS, verified previous independent of corrupt/missing current, generation increment and previous clear, safe atomic publication. Two 2,460-assertion suites (4,920), 664 K-A and 2,111 K-B regressions, 38,558 parser cases, 30 independent consumer assertions. 20 real rollback SIGKILL trials. 360 timed launches: healthy G 49.620/48.138 vs KC 1.664/1.604 ms; missing current G 46.810/47.980 vs KC 1.547/1.705 ms. Held-lock manager RSS 13,576 vs 52 KiB. No physical or production acceptance.

**[R23-K-B native staged status/recovery](research/R23-K-B.md) · [Reproduce](r23kb/)**

15,061-byte static literal-byte manager reuses the exact published parser and 7,942 B pinned tool references. Shared status, exclusive recover, canonical active-stage validation, safe pending cleanup and parent sync. Two integrated suites 2,117/2,113 assertions, 664 K-A regression, 38,558 parser cases and 29 independent compatibility assertions; 32 real SIGKILL trials. 480 timed launches: active-status G 50.567/47.186 vs KB 1.898/1.549 ms, active-recover G 47.271/46.511 vs KB 1.725/1.531 ms. Held-lock RSS 13,578 vs 52 KiB. External rollback retained; no physical or production acceptance.

**[R23-K-A native staged activation](research/R23-K-A.md) · [Reproduce](r23ka/)**

15,215-byte direct-byte static activation, 7,942 B pinned embedded tool references, zero shared runtime libraries. Two 664-assertion final suites (1,328 total), 20 real SIGKILL publication-boundary trials, 24 competing-writer trials, two real lock timeouts and post-commit stdout failure; unchanged J-C consumer and external recovery/rollback verified. 240 matched timed launches: G first wall medians 122.058/132.010 vs KA 2.956/3.519 ms; replacement 135.295/108.497 vs 6.912/4.535 ms. Held-lock live RSS 13,588 vs 52 KiB. Canonical CLI, trusted namespace, no physical durability or production acceptance.

**[R23-J-C native absolute deadline](research/R23-J-C.md) · [Selected](r23jc-abs/) · [Retained relative candidate](research/R23-J-C-RELATIVE.md)**

15,392-byte selected literal-byte native coordinator (+873 B vs J-B) uses one absolute CLOCK_MONOTONIC timerfd for the 10-second operation budget, bounded shared-lock admission under exclusive contention and both child waits; J-A/J-B checks retained. Relative ppoll candidate retained with reproducible stale-timeout failure: two post-deadline resumes took 10,010.543/10,048.732 ms vs 3.570/1.142 ms selected (observer exit/reap). Two selected final suites each 169 parity + 245 lifecycle + 452 compatibility + 103 deadline assertions and 760 seeded cases (1,938 assertions + 1,520 cases); 24 deadline cases, four paired-race runs. 168 matched timed launches; healthy wall medians J-B 1.915/1.770 vs 1.928/1.650 ms; contention adds wall/CPU cost; live coordinator RSS 48 KiB both. No hard arbitrary-I/O deadline, rollback, physical or production acceptance.

**[R23-J-B native coordinator compatibility](research/R23-J-B.md) · [Reproduce](r23jb/)**

14,519-byte literal-byte native coordinator (+860 B vs J-A) accepts relative parent and bounded positive ASCII decimal spellings, with exact canonical state, no-symlink path checks and direct-child death lifecycle unchanged; adds fixed best-effort coordinator diagnostics. Two final suites each 169 parity + 245 lifecycle + 330 differential assertions and 760 seeded cases (1,488 assertions + 1,520 cases total); fresh J-A 415. 14 additional H-compatible successes vs I/J-A, seven H successes intentionally refused. 40 canonical four-way groups and 40 compatibility H/J-B pairs (240 launches); canonical wall medians H 52.874/51.822 vs J-B 1.903/1.900 ms, J-A 1.934/1.809 ms; 8 live groups coordinator RSS 48 KiB for native. No repeatable incremental speed win, no full H parity or production acceptance.

**[R23-J-A native direct-child death lifecycle](research/R23-J-A.md) · [Reproduce](r23ja/)**

13,659-byte byte-authored native coordinator (+178 B vs I) arms direct-child parent-death SIGKILL and checks parent PID before exec, resets/unblocks INT/TERM. Two final suites each 170 parity + 245 lifecycle assertions (830 total), fresh I 170; 12 H/I orphan commits demonstrated, 24 J-A real target deaths, 12 prearm refusals after resume, 12 armed stopped-child deaths. 60 matched I/J-A pairs wall medians 2.150/1.981 vs 2.076/2.048 ms; 10 live pairs coordinator RSS 48 KiB both. No repeatable speed win, no atomic revocation or physical/production acceptance; strict CLI retained.

**[R23-I native active-stage launch coordinator](research/R23-I.md) · [Reproduce](r23i/)**

13,481-byte direct-authored static native ELF (7,942 B embedded unchanged signed tool references) replaces Python launch hot path for narrower canonical CLI. Exact committed pointer, shared lock, stage/tool identities, six-sealed verifier/launcher and native target timeout/reap. Two 170-assertion suites (340 total), 66 stage mutations, six live targets, four post-seal substitutions and two real timeouts; fresh H regression 155. 60 matched H/I pairs: wall medians 51.610/47.259 vs 1.944/1.946 ms (26.55×/24.29×); 10 live blocked-target pairs coordinator RSS 13,572 vs 48 KiB. No dynamic runtime libraries on native hot path; setup unchanged. Narrower CLI, no physical or production acceptance.

**[R23-H verified active-stage static launch](research/R23-H.md) · [Reproduce](r23h/)**

External Python consumer requires exact committed active generation/name, holds shared directory lock, verifies both tools and full profile, then executes signed six-sealed launcher; unchanged R23-C independently verifies and seals target. Two 155-assertion suites (310 total), 66 stage file mutations denied, six live target identity observations, two competing two-writer trials and two real target timeouts. Fresh R23-G regression 225 assertions. 60 matched C/H pairs: wall medians 0.666/0.674 vs 72.929/69.397 ms; added scope and substantial overhead. No new native instructions, physical durability or production acceptance.

**[R23-G verified staged activation and rollback](research/R23-G.md) · [Reproduce](r23g/)**

External Python orchestration revalidates staged tools and profile, locks the trusted parent and atomically replaces one generation/current/previous pointer. Two 225-assertion suites (450 total), 36 actual SIGKILL trials, 66 staged file mutations and 24 competing-writer trials; exact prior/next recovery and one-step rollback verified. Fresh R23-F regression 623 + 140 assertions. 60 matched F/G pairs: wall medians 117.718/100.357 vs 215.064/180.917 ms. No new native instructions, physical durability or production acceptance; single pinned release.

**[R23-G-ALT supplemental stage-sync and rollback evidence](research/R23-G-ALT.md) · [Reproduce](r23g-alt/)**

Independent alternate frozen against R23-F, reconciled after canonical R23-G. External 8,690 B orchestration additionally requests stage-data fsync and retains a reversible active/previous pair; no generation check. 238 lifecycle + 140 packaged assertions per final-format suite (1,134 across three), 45 real SIGKILL trials, 99 staged file mutations. 60 pre-staged verify/activate pairs: wall medians 65.884/62.146 vs 72.932/68.962 ms, wait4 maxRSS medians 30,068/30,400 KiB for both. No new native instructions or physical durability. Different, incompatible pointer/lock protocol; disposable parents only. Canonical R23-G retained; did not change R23-H scope.

**[R23-F authenticated archive private staging](research/R23-F.md) · [Reproduce](r23f/)**

External Python packaging orchestration integrates unchanged R23-E native sealed admission, R23-A parser with authenticated in-memory catalog and R23-B sealed verifier. New private 33-file stage (31 profile + 2 signed tools); no original release path reopen or new native instructions. 623 staging + 140 packaged assertions per run, 1,526 across two runs; all 33 injected partial writes cleaned up per run, explicit cleanup-failure residue reported. 60 matched A/F pairs: wall medians 67.643/63.027 vs 88.882/82.386 ms. No activation, atomic install, production signing or physical durability.

**[R23-E immutable signed-release admission](research/R23-E.md) · [Reproduce](r23e/)**

Two 4,272-byte byte-authored native ELFs admit and independently consume a sealed 59,326-byte signed record via SCM_RIGHTS; a separate test-only probe stops after verification. 3,577 assertions per run, 7,154 across two runs; 2,048 envelope and 973 sampled payload mutations rejected without FD per run, 12 controlled source substitutions retained originals, 2 killed producers delivered no FD. 120 matched D/admit/chain triples: wall medians 1.410/1.326, 1.453/1.473, 2.882/2.904 ms respectively. Existing lab key/libsodium, 2,596,384 B installed library files; no production signing, atomic staging or install.

**[R23-D signed laboratory SDK release envelope](research/R23-D.md) · [Reproduce](r23d/)**

4,272-byte byte-authored native verifier approves one exact 59,326-byte release record using pinned lab Ed25519 key and four SHA-256 identities (catalog, archive, profile verifier, launcher). 3,327 assertions per run; 6,654 across two runs, including 2,048 envelope bit flips and 973 sampled payload mutations per run. 120 matched native/Python fresh process pairs: wall medians 1.704/1.654 vs 61.236/60.022 ms including interpreter startup. Reuses libsodium and R22-I SHA; 2,596,384 B installed shared-library files. Public test key only; no production signing, atomic install or use-after-verify guarantee.

**[R23-C native verified static-component launch](research/R23-C.md) · [Reproduce](r23c/)**

3,065-byte static byte-authored launcher executes six pinned static SDK components by post-seal SHA-256 of an executable memfd then execveat of the same FD. 301 assertions per run, 602 across two runs; 18 controlled post-seal source overwrite/replacement/root-rename trials per run all executed original bytes, 72 direct sealed-FD mutation denials per run. 160 matched direct/sealed pairs; sealed wall median 0.489/0.409 ms vs direct 0.383/0.334 ms (overhead 0.106/0.075 ms). No shared runtime libraries; not an atomic tree snapshot, runtime sandbox or production acceptance.

**[R23-C-ALT supplemental sealed launch evidence](research/R23-C-ALT.md) · [Reproduce](r23c-alt/)**

Independent R23-B-parent two-reader alternate, reconciled after canonical R23-C. 2,317-byte launcher; 3,930 assertions per retained suite (11,790 across three), 3,668 executable-byte mutations per suite, 36 total post-seal source-substitution trials, 320 matched direct/alternate pairs and 96 live memory observations. All eight matched wall/CPU median cells slower than direct. Four-seal narrower policy, not a replacement for canonical six-target launcher; did not change R23-D scope.

**[R23-B native SDK integrity verifier](research/R23-B.md) · [Reproduce](r23b/)**

4,877-byte static byte-authored ELF verifies all 31 pinned files and seven directories of the frozen R23-A extracted profile. 449 cases per run, 898 across two final-suite runs; byte-identical ELF and hex. 160 matched native/Python launch pairs: native wall medians 1.615/1.656 ms vs 31.790/31.188 ms (includes interpreter startup; ordinary oracle, not equivalent concurrent security). No runtime Python or shared libraries for verification; external extraction/testing remain. No atomic snapshot, publisher signature or production acceptance.

**[R23-A native laboratory SDK profile](research/R23-A.md) · [Reproduce](r23a/) · [Archive](r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz)**

Versioned laboratory profile 1.0.0: 41,012-byte reproducible archive, 11 native ELFs and five raw native modules/images (87,880 payload bytes). 26/26 unchanged upstream source blobs matched; 81 packaging assertions plus 140 integration assertions on each of two independent extracted runs (361 executions, 221 distinct). All passed. No new native instructions; external Python packaging/test glue. Real listener, physical durability, stable universal ABI and production acceptance remain open.

**[R22-S6 broker-death recovery](research/R22-S6.md) · [Reproduce](r22s6/)**

Two 12,472-byte native supervisors; unchanged listener, handoff checks broker lifetime before response construction/write. 1,532 assertions passed including 690 recovery checks across 40 native checkpoint trials: 18 prior/no ACK, 18 committed/no ACK, four committed/exact signed ACK. Fresh signed query/retry/replay resolved all. 180 matched S5/S6 pairs and 40 memory observations; mixed performance. Real listener and physical durability pending; non-atomic revocation race demonstrated.

**[R22-S5 broker lifetime and revocation](research/R22-S5.md) · [Reproduce](r22s5/)**

Two 12,472-byte native supervisors; unchanged listener, handoff binds socket-derived broker pidfd and revokes admission on peer death. 842 assertions passed, including 43 lifetime checks with retained control endpoint, stopped worker, queued advance and independent worker check; committed state unchanged. 180 matched S4/S5 pairs and 40 memory observations; mixed wall results. Real listener blocked by EPERM; atomic commit-race recovery remains open.

**[R22-S4 native broker identity](research/R22-S4.md) · [Reproduce](r22s4/)**

Two 12,472-byte native supervisors; listener byte-identical to S3, handoff pins kernel broker PID/UID/GID at startup and per message. 799 assertions passed, including 24 different live PID senders at same UID/GID denied with exact state preserved. 180 matched S3/S4 pairs and 40 memory observations; mixed performance. Real listener blocked by EPERM; broker lifetime/PID reuse remains open.

**[R22-S3 absolute supervisor deadline](research/R22-S3.md) · [Reproduce](r22s3/)**

Two 12,472-byte native supervisors with absolute monotonic worker expiry and unchanged UID/signed protocol. 625 assertions passed; 12 unexpected supervisor-death trials killed/reaped workers and preserved state. Stopped-worker expiry 6.001 s, expired timer acted 0.271 ms after resume. 180 matched S2/S3 pairs and 40 memory observations; timing lower in this run, no repeatable speed claim. Real listener still blocked by EPERM.

**[R22-S2 per-operation native authority policy](research/R22-S2.md) · [Reproduce](r22s2/)**

Two 12,472-byte native supervisors with independent query/advance UID roles and unchanged signed wire. 537 handoff assertions passed (278 compatibility + 259 role); denied signed advances leave exact state unchanged. 180 matched S1/S2 pairs, S2 slower in all four wall medians and both batch CPU results. Real listener blocked by EPERM; distinct live UID processes and production acceptance remain open.

**[R22-S2-REPLICA independent resource evidence](research/R22-S2-REPLICA.md) · [Reproduce](r22s2-replica/)**

Independent S1-parent run, reconciled after canonical S2; both executables and hex artifacts have exactly identical Git blob and SHA-256 hashes. 466 separate assertions, 180 matched steady pairs, 30 startup pairs and 60 live memory observations. Contrary steady timing results vs canonical, mixed startup; no speed win. Canonical S2 and R22-S3 next unchanged.

**[R22-S1 persistent native authority](research/R22-S1.md) · [Reproduce](r22s1/)**

Two 12,472-byte native supervisor ELFs. Trusted Unix FD-handoff lab verified: 278 assertions, kernel UID gate, exact signed protocol, one worker, bounded timeout and shutdown/recovery; 180 matched Q/S1 pairs, four wall medians and both batch CPU results improved. AF_UNIX stream listener implemented but acceptance blocked by EPERM; production credentials and physical validation open.

**[R22-R2 authenticated native consumers](research/R22-R2.md) · [Reproduce](r22r2/)**

Two 12,464-byte native consumers independently authenticate fresh authority queries and compare exact read-only private cache snapshots before RX execution. 17,418 assertions; 1,922 cache and 1,114 wire mutations rejected by both. 180 matched P/R2 pairs (540 native launches); all matched wall/CPU medians slower. No continuous revocation, production credentials, remote service or physical validation.

**[R22-R1 authenticated cache writer](research/R22-R1.md) · [Reproduce](r22r/)**

12,464-byte native authenticated cache writer; 4,672 assertions including 1,114 wire mutations, cache restoration, stage substitution, lost ACK, contention and process-kill recovery. 180 matched Q/R1 pairs (720 native launches); added cache durability slower in all four wall/CPU medians. Independent consumer freshness, remote service and physical durability remain open.

**[R22-Q authenticated anchor transport](research/R22-Q.md) · [Reproduce](r22q/)**

8,368-byte native client and 12,472-byte authority worker; deployment-bound signed tickets and nonce-bound signed responses, atomic compare-and-advance and fresh-query recovery. 4,431 assertions; 865 malformed requests and 1,114 mutated responses rejected. 180 native socketpair transactions/360 launches, five-second deadline verified. Public test keys, no remote service or native cache integration yet.

**[R22-P independent lab anchor](research/R22-P.md) · [Reproduce](r22p/)**

8,368-byte native manager and both consumers use a separately trusted authoritative anchor with cache recovery. 10,200 assertions including 2,229 mutated caches rejected by both consumers and 15 kill checkpoints; full cache restore rejected against unchanged anchor. 180 matched launches, four of six wall/CPU medians slower. Both-state restore still replayable; TPM unavailable.

**[R22-O signed transition counter](research/R22-O.md) · [Reproduce](r22o/)**

8,368-byte native manager and two native consumers; signed monotonic transition ticket persisted atomically with the release. 16,436 assertions including 2,245 malformed records rejected in four contexts; stale/skip/overflow denied and explicit rollback advances sequence. All six wall/CPU medians slower in 180 matched launches. Full trusted-state restoration still permits replay; independent anchor remains open.

**[R22-N persistent signed active envelope](research/R22-N.md) · [Reproduce](r22n/)**

4,272-byte native manager retains the full 6,479-byte signed envelope; two 8,368-byte native consumers independently authenticate it. 12,493 assertions, including 3,058 malformed active cases rejected by each consumer. 180 matched lifecycle launches; update/rollback slower in both repeats. Test key and cooperative root only; replay protection remains open.

**[R22-M signed snapshot activation](research/R22-M.md) · [Reproduce](r22m/)**

8,368-byte native signed lifecycle ELF, immutable signed source snapshot and staged payload comparison, 3,187 assertions including 1,525 mutation rejects. 180 matched launches; all six signed wall/CPU medians slower. Test keys and cooperative directory only; raw active format retained.

[R22-M-ALT supplemental verification](research/R22-M-ALT.md) · [Reproduce](r22m-alt/)

Independent R22-L-parent alternate, reconciled after canonical M/N. 15,091 exact active-state/status checks, including 2,304 envelope bit flips and 12,670 payload byte mutations through the lifecycle. 90 matched K/ALT pairs, 120 early-exit launches, ten stopped-child memory observations; ALT slower in every matched wall/CPU median. Canonical M/N and next roadmap unchanged.

[R22-L signed release manifests](research/R22-L.md) · [Reproduce](r22l/)

4,272-byte native ELF and 1,326-byte callable verifier. Both test releases passed. All 2,304 message/signature bit flips and 12,670 payload changes were rejected. Public test key only. Uses installed libsodium. Lifecycle integration remains open.

**[R22-K · Native directory-FD confined lifecycle](research/R22-K.md)** · [Artifacts and ABI](r22k/) · [Benchmark](r22k/run/summary.csv)

| Manager | Loader | Assertions |
|---:|---:|---:|
| 3,894 B | 2,754 B | 12,788 |

3,894-byte native lifecycle ELF and 2,754-byte loader, inherited private dirfd, bounded component names, openat2 O_PATH before readable open, descriptor identity/owner/mode/link checks. 12,788 assertions including 12,670 operation-policy mutation rejects; root and inode replacement, stage negatives and syscall failure injection passed. 90 matched operation pairs; both update wall medians slightly slower, no overall speed claim. Foreign UID and socket inode fixtures blocked; cooperative private directory and trusted procfs only.

**[R22-J · Native version-aware package lifecycle](research/R22-J.md)** · [Artifacts and ABI](r22j/) · [Benchmark](r22j/run/summary.csv)

| Lifecycle manager | Exchange consumer | Independent ping consumer |
|---:|---:|---:|
| 3,029 B | 4,131 B | 3,477 B |

3,029-byte native lifecycle manager, two exact pinned metadata versions and two consumer ELFs. 12,668 nonapproved mutations and 1,602 native lookup negatives rejected; 6 kill checkpoints, stage revalidation, 4 injected syscall failures, 60 actual activations with 456 exact concurrent-reader snapshots. 90 matched native/Python pairs; repeat 2 update 0.427 vs 20.110 ms including interpreter startup on tmpfs, not compiled-language or physical storage benchmark. Cooperative local directory, supplied rollback package; no signing/power-loss claim.

**[R22-I · Native pinned external SDK loader](research/R22-I.md)** · [Artifacts and ABI](r22i/) · [Benchmark](r22i/run/launch-summary.csv)

| Native SHA-256 | Loader | External ELF | External catalog |
|---:|---:|---:|---:|
| 965 B | 1,736 B | 3,422 B | 6,335 B |

Native pinned external package loading: 965-byte scalar SHA-256, 1,736-byte loader, 3,422-byte external exchange ELF plus frozen 6,335-byte catalog. 196 hash oracle matches, 6,335 single-bit package substitutions rejected, ten re-pinned bad metadata rejects, RX write fault and forced mprotect failure cleanup, 36 valid transfers. 270 paired groups (540 launches); external executable 57.22% smaller but one-consumer total 21.98% larger, external wins 4/18 wall and 2/18 CPU medians. No signature or generic path sandbox.

**[R22-H · Integrated native networking SDK](research/R22-H.md)** · [Artifacts and ABI](r22h/) · [Catalog](r22h/catalog.json)

| Native catalog | Resolver | Integrated exchange ELF |
|---:|---:|---:|
| 6,335 B (3 components, 5 exports) | 267 B | 7,999 B |

A 6,335-byte immutable v1.0 network catalog integrates three exact frozen public components and five exports, with a 267-byte strict native resolver and 7,999-byte independent static exchange ELF. 815 native metadata/argument rejects, 18 offline integrity negatives, 20 independent resolved-engine checks, 36 native full exchanges; 270 timed launches and 15 live memory observations. Both public engines share one sealed 4 KiB SDK page; no shared user libraries. Prior regressions passed. Metadata-only resolver is not code authenticity or external package loader.

**[R22-G1 · Private native client optimization](research/R22-G1.md)** · [Executable and candidates](r22g1/) · [Benchmark](r22g1/run/summary.csv)

| Repeat 2, 16 × 1 MiB | Frozen 4 KiB | Selected 64 KiB | Native processes |
|---|---:|---:|---:|
| Wall | 58.629 ms | 42.902 ms | 49.515 ms |
| Client CPU | 38.067 ms | 33.275 ms | 39.066 ms |
| Throughput | 272.901 MiB/s | 372.946 MiB/s | 323.133 MiB/s |

Selected 6,347-byte private 64 KiB send client; original public 4 KiB ABI unchanged. Two repeats of six-way comparison, 1,008 batches; 16 × 1 MiB repeat 2 wall 58.629 → 42.902 ms (26.83% lower), throughput 272.901 → 372.946 MiB/s (36.66% higher). All five large/mixed cells in both repeats beat frozen and R22-E; all 14 wall/CPU medians beat both C clients. Tiny-cell losses retained; ptrace profiling blocked; native interoperability and partial send/EAGAIN verified.

**[R22-G · Native multiplexed client](research/R22-G.md)** · [Client and experimental ABI](r22g/) · [Benchmark](r22g/run/summary.csv)

| Repeat 2, 16 concurrent sessions | Native mux | Dynamic C mux | Static C mux | Native processes |
|---|---:|---:|---:|---:|
| Mixed sizes wall | 19.091 ms | 29.527 ms | 29.598 ms | 21.088 ms |
| 1 MiB each wall | 56.716 ms | 92.958 ms | 89.542 ms | 52.387 ms |
| 1 MiB each CPU | 37.345 ms | 72.389 ms | 69.284 ms | 40.689 ms |

975-byte public client progress engine, 6,347-byte native mux ELF and exact PZE1 receipt/EOF validation. 16 simultaneous 1 MiB native client-to-R22-F1 receiver transfers, 18 malformed receipt cases per build and independent stalled-peer isolation. 168 matched four-way groups, wins all 14 wall and CPU medians against both C clients; process-per-session large wall losses retained. Lab only; local source/sink not network deadline or durability guarantee.

**[R22-G-ALT · Supplemental client evidence](research/R22-G-ALT.md)** · [Artifacts](r22g-alt/) · [Direct canonical comparison](r22g-alt/run/canonical-summary.csv)

| Repeat 2, 16 × 1 MiB | Alternate | Canonical R22-G |
|---|---:|---:|
| Wall | 58.305 ms | 62.009 ms |
| Client CPU | 38.899 ms | 41.222 ms |

Independent R22-F1-parent alternate, reconciled after canonical R22-G arrived. 983-byte engine and 6,355-byte ELF; 144 four-way groups and 96 direct canonical pairs. All 18 wall/CPU cells win against both matched C variants; process comparison mixed, no repeatable overall alternate win. Dedicated startup and actual healthy child FD closure evidence; canonical R22-G and next R22-G1 unchanged.

**[R22-F1 · Paired native session hashing](research/R22-F1.md)** · [Selected executable and private ABI](r22f1/) · [Benchmark](r22f1/run/pair-summary.csv)

| Repeat 2, 16 simultaneous 1 MiB streams | Frozen R22-F | Paired native | Dynamic C | Static C | Native processes |
|---|---:|---:|---:|---:|---:|
| Wall | 37.803 ms | **28.179 ms** | 70.897 ms | 70.000 ms | 41.389 ms |
| CPU | 33.930 ms | **24.768 ms** | 66.844 ms | 66.101 ms | 35.828 ms |
| Goodput | 423.248 MiB/s | **567.807 MiB/s** | 225.680 MiB/s | 228.571 MiB/s | 386.572 MiB/s |

Selected 6,450-byte direct-byte receiver stages up to 4 KiB per session, then overlaps two independent FNV-1a chains; original public R22-F ABI unchanged. All eight wall and eight CPU median cells beat frozen R22-F, reuse, both C mux builds and R22-E processes in the six-way experiment; 16.90–27.13% wall reduction vs frozen, same full-session memory. Failed unroll/readiness reuse experiments retained. Lab evidence only, not production or physical hardware acceptance.

**[R22-F · Native same-process session engine](research/R22-F.md)** · [Engine and ABI](r22f/) · [Raw benchmark](r22f/run/summary.csv)

| Repeat 2, 8 concurrent sessions | Native mux | Dynamic C mux | Static C mux | Native process |
|---|---:|---:|---:|---:|
| 64 KiB each, wall | 1.985 ms | 4.074 ms | 3.956 ms | 4.286 ms |
| 1 MiB each, wall | 26.857 ms | 52.385 ms | 45.314 ms | 25.195 ms |
| Empty RSS/PSS | 32/28 KiB | 564/131 KiB | 604/596 KiB | 220/132 KiB |

974-byte direct-machine-byte session engine, 6,192-byte standalone ELF, 16 concurrent maximum-size streams, independent deadlines and backpressure. 144 matched four-way groups; native mux wins all 12 wall/CPU median cells against both C mux builds, but some R22-E process comparison losses remain. Next R22-F1 large-stream optimization; preserve 4 KiB bounded progress. Lab only, not process security isolation or durable output.

**[R22-E · Independent native framed-data transfer](research/R22-E.md)** · [Native apps and protocol](r22e/) · [Raw benchmark](r22e/run/summary.csv)

| Repeat 2, 1 MiB | Native | Dynamic C | Static C |
|---|---:|---:|---:|
| Process-pair wall | 6.154 ms | 7.779 ms | 7.021 ms |
| Launch-inclusive goodput | 162.501 MiB/s | 128.547 MiB/s | 142.436 MiB/s |
| Child CPU | 5.758 ms | 7.393 ms | 6.610 ms |
| Server RSS/PSS | 1052/1048 KiB | 1588/1155 KiB | 1628/1620 KiB |

Arbitrary binary input, exact receiver output, verified length/hash receipt, 8 isolated concurrent native sessions, 6 native/C interoperable cross-pairs; 240 matched three-way transaction groups. Native wins all eight wall/CPU medians against both C variants. No production or physical hardware claim.

**[R22-D2 · Standalone native network SDK bootstrap](research/R22-D2.md)** · [Native resolver and ELF consumers](r22d2/) · [Tests](r22d2/run/tests.txt)

| Artifact | Bytes |
|---|---:|
| Native resolver | 1,866 |
| Native bootstrap including SDK | 4,213 |
| Each standalone native ELF | 4,719 |

Kernel auxv and versioned ELF symbol discovery, anonymous RW copy then RX seal, exact live bound/fallback slot verification. 75 explicit resolver rejects, 1,000 mutated-image trials and 60 successful native pairs. Startup-inclusive bound median slightly slower in both repeats; prior direct-call result retained. No host loader needed by native consumers.

**[R22-D1 · Kernel vDSO clock optimization](research/R22-D1.md)** · [SDK and loader](r22d1/) · [Matched timings](r22d1/run/summary.csv)

| Direct-call median, 4 KiB | Original native | Bound native | Optimized C |
|---|---:|---:|---:|
| Repeat 1 | 5.058 µs | 4.427 µs | 4.637 µs |
| Repeat 2 | 5.048 µs | 4.417 µs | 4.627 µs |

Trusted load-time kernel vDSO binding preserves every deadline check and the 32-byte v1 context. Bound native wins all eight median cells; unbound syscall fallback loses all eight against original native. 1,920 matched four-way groups; standalone native binder remains open.

**[R22-D · Reusable network context](research/R22-D.md)** · [SDK and native fixtures](r22d/) · [Raw timings](r22d/run/samples.csv)

| Direct-call median, 4 KiB | Native | Optimized C |
|---|---:|---:|
| Repeat 1 | 4.987 µs | 4.547 µs |
| Repeat 2 | 4.977 µs | 4.536 µs |

32-byte context, four ABI calls, two independent direct-byte consumers, 52 checks per build and 960 matched transaction pairs. Native loses all eight direct-call median cells; optimization remains open. Prior standalone native results retained.

**[R22-C · Versioned native local protocol](research/R22-C.md)** · [Native client/server](r22c/) · [Repeat benchmark](r22c/repeat/summary.csv)

| Repeat end-to-end median | Native R22-C | Dynamic C | Static C |
|---|---:|---:|---:|
| Empty | 1.485 ms | 2.846 ms | 2.137 ms |
| 64 B | 0.849 ms | 2.736 ms | 1.550 ms |
| Random 4 KiB | 1.189 ms | 3.420 ms | 2.850 ms |
| Text 4 KiB | 1.252 ms | 3.344 ms | 2.532 ms |

Strict version-1 framing, kernel UID/PID policy and absolute deadline; verified on broker-provided Unix streams. 1,728 matched timed child launches; native median wins all equivalent C cells in both runs. Standalone abstract listener and actual cross-UID testing remain open. [Checkpoint](RESEARCH-STATE.md).

**[R22-C-TCP · Independent strict versioned TCP alternative](research/R22-C-TCP.md)** · [Native apps](r22c-tcp/) · [Wire checks](r22c-tcp/run/wire.csv) · [Repeat benchmarks](r22c-tcp/repeat/summary.csv)

| Repeat end-to-end median | Native TCP alternative | Dynamic C | Static C |
|---|---:|---:|---:|
| Empty | 0.758 ms | 2.771 ms | 2.204 ms |
| 64 B | 0.619 ms | 2.585 ms | 2.307 ms |
| Random 4 KiB | 1.165 ms | 3.261 ms | 2.352 ms |
| Text 4 KiB | 1.280 ms | 3.274 ms | 2.739 ms |

Separately developed from R22-B, published without overwriting the canonical R22-C Unix-stream research. Exact IPv4 peer-address policy and strict v1 envelope, 2,775 wire/CLI/direct/interop checks, 33 deadline cases and 2,048 timed child launches. No local identity authentication; repeat native R22-B CPU/timing wins retained. No matched TCP-vs-Unix transport claim.

**[R22-B · Absolute monotonic transaction deadline](research/R22-B.md)** · [Native client/server](r22b/) · [Deadline cases](r22b/run/deadline.csv) · [Repeat benchmark](r22b/repeat/summary.csv)

| Repeat end-to-end median | Native R22-B | Dynamic C | Static C |
|---|---:|---:|---:|
| Empty | 1.060 ms | 3.033 ms | 2.760 ms |
| 64 B | 0.753 ms | 2.791 ms | 1.483 ms |
| Random 4 KiB | 1.971 ms | 3.260 ms | 2.270 ms |
| Text 4 KiB | 1.003 ms | 3.111 ms | 2.375 ms |

One monotonic network budget covers accept/connect, partial I/O and EOF. 2,048 matched timed child launches; new native wins all equivalent C cells in both runs, but added deadline checks cost CPU relative to R22-A. 136 frozen wire cases and independent slow-fragment/stop-resume tests pass. [Checkpoint](RESEARCH-STATE.md).

**[R22-A · Native loopback TCP digest service](research/R22-A.md)** · [Client, server and ABI](r22a/) · [Primary raw pairs](r22a/run/samples.csv) · [Static C pairs](r22a/run/static/samples.csv)

| Random 4 KiB median | Native / Dynamic C | Native / Static C (separate series) |
|---|---:|---:|
| Server startup | 0.298 / 0.807 ms | 0.289 / 0.658 ms |
| Client round trip | 0.594 / 1.138 ms | 0.573 / 0.915 ms |
| Client executable | 1,146 / 14,544 B | 1,146 / 676,296 B |
| Server executable | 1,174 / 14,544 B | 1,174 / 676,296 B |

1,024 timed child launches in two matched series; 598 direct-call checks, independent protocol and malformed-input tests. Static native ELFs have no external user-space shared-library dependency. Local one-request prototype only; no authentication or aggregate deadline. R21-B VM/device power-cut evidence remains blocked.

**[R21-C2 · Standalone static versioned storage](research/R21-C2.md)** · [Native apps](r21c2/) · [Run 1](r21c2/run/summary.csv) · [Repeat](r21c2/repeat/summary.csv)

| Previously losing workload (repeat) | Native static | C dynamic | C static |
|---|---:|---:|---:|
| Commit, 32 | 2.857 ms | 3.796 ms | 3.477 ms |
| Get, 32 | 1.449 ms | 1.856 ms | 1.853 ms |
| Snapshot, 32 | 0.917 ms | 2.253 ms | 1.824 ms |
| Snapshot, 255 | 1.634 ms | 2.330 ms | 2.559 ms |

Five 1,834-byte static ELF apps; all four previous losses reversed in both 2,880-launch runs. Static C retains other wall-clock wins. QEMU installation blocked, actual VM verification open. [Research checkpoint](RESEARCH-STATE.md).

**[R21-C · Versioned multi-object transactional storage](research/R21-C.md)** · [Native apps](r21c/) · [720 raw launches](r21c/run/samples.csv)

| 255-generation median | Native | C -O3 native |
|---|---:|---:|
| Commit | 6.309 ms | 6.607 ms |
| Get | 1.938 ms | 2.249 ms |
| Check | 1.977 ms | 1.981 ms |
| Recover | 1.825 ms | 2.132 ms |
| Snapshot | 3.515 ms | 3.253 ms |

Atomic multi-object commit, historical reads, generation CAS, tombstones and recovery; native faster in 11/15 benchmark cells. 24 real checkpoint SIGKILL cases, 24 modeled persisted images. QEMU power-cut harness supplied but not executed; physical loss verification remains open.

**[R21-B · Crash-consistent native binary storage](research/R21-B.md)** · [Native apps and ABI](r21b/) · [512 raw launches](r21b/run/samples.csv)

| Random 8 MiB median | Native | C -O3 native |
|---|---:|---:|
| Commit | 35.655 ms | 36.869 ms |
| Get | 25.538 ms | 29.333 ms |
| Check | 22.839 ms | 24.509 ms |
| Recover | 24.140 ms | 26.790 ms |

Atomic single-object publication with file and directory fsync, explicit uncertain status and pending cleanup. 44 checkpoint SIGKILL cases plus production partial-input kill. Power-loss validation remains open.

**[R21-A · Native framed binary records](research/R21-A.md)** · [Pack, unpack and verify](r21/) · [432 raw launches](r21/run/samples.csv)

| Random 8 MiB median | Native | C -O3 native |
|---|---:|---:|
| Pack | 27.745 ms | 30.226 ms |
| Unpack | 24.251 ms | 26.357 ms |
| Verify | 23.578 ms | 24.829 ms |

Independent versioned framing and bounded validation, reused CRC ABI. Future [OS direction](architecture/OS-DIRECTION.md) is binary-first and architecture-independent; this is not a bootable OS or durable storage engine.

**[R20-C3 · Paired AVX2 statistics](research/R20-C3.md)** · [Direct byte apps](r20c3/) · [2,282 raw launches](r20c3/run/samples.csv)

| Median wall | Native C3 | Original SIMD C |
|---|---:|---:|
| Text 8 MiB | 2.632 ms | 2.657 ms |
| Single word 8 MiB | 2.897 ms | 3.046 ms |
| Text 64 MiB | 14.060 ms | 18.273 ms |
| Single word 64 MiB | 16.774 ms | 21.942 ms |

Small 8 MiB wall differences are inconclusive; CPU time and larger input demonstrate the improvement. Stronger equal-buffer AVX2 C wins the 8 MiB wall comparisons, while C3 wins both 64 MiB median wall comparisons. Portable fallback retained.

**[R20-C2 · Native statistics and stream audit](research/R20-C2.md)** · [Apps and ABI](r20c2/) · [520 raw launches](r20c2/run/samples.csv)

| 8 MiB random median | R20-C2 | Scalar C -O2 | SIMD C |
|---|---:|---:|---:|
| Stats | 2.997 ms | 16.017 ms | 4.251 ms |
| Audit (stats + CRC-32) | 22.833 ms | 33.032 ms | 27.760 ms |
| Stats executable | 5,059 B | 14,488 B | 18,584 B |

One feature check per stream; original portable C1 fallback and unchanged ABI. SIMD C wins on text and single-word stats, so the result is workload-specific. The first, slower dispatch attempt is retained.

**[R20-C1 · SIMD streaming statistics](research/R20-C1.md)** · [Native bytes and tests](r20c/) · [180 raw launches](r20c/run/samples.csv)

| Matched median | R20-B | R20-C1 | C (-O2 -s) |
|---|---:|---:|---:|
| Empty input | 1.156 ms | 0.965 ms | 0.945 ms |
| Random 8 MiB | 22.805 ms | 4.460 ms | 15.820 ms |
| Text 8 MiB | 16.020 ms | 4.256 ms | 15.893 ms |
| Whitespace 8 MiB | 14.302 ms | 4.270 ms | 14.517 ms |
| Single word 8 MiB | 14.276 ms | 4.075 ms | 10.986 ms |
| Executable | 4,517 B | 4,815 B | 14,488 B |

R20-C1 retains the native streaming ABI and libc-only loader. In this lab the SSE2 statistics loop reduced median random-input elapsed time by 80.4% versus R20-B and 71.8% versus the unchanged scalar C baseline. [96 isolated component timings](r20c/run/component.csv), exhaustive mask/byte tests and guarded chunk boundaries support the result; physical desktop and production gates remain open.

**[R20-B · Minimal native CLI loader](research/R20-B.md)** · [SDK and applications](r20b/) · [144 raw launches](r20b/run/samples.csv)

| Matched median | R20-A | R20-B | C |
|---|---:|---:|---:|
| CRC startup | 12.425 ms | 1.054 ms | 0.844 ms |
| CRC 8 MiB | 33.457 ms | 22.071 ms | 25.460 ms |
| Stats startup | 9.747 ms | 0.910 ms | 0.943 ms |
| Stats 8 MiB | 31.592 ms | 19.279 ms | 15.460 ms |
| Resolved shared libraries | 63 | 1 | 1 |

R20-B retains the exact R20-A payloads and removes implicit GTK/SQLite dependencies from the CLI loader.

**[R20-A · Reusable streaming ABI](research/R20-A.md)** · [Two native CLI apps](r20/) · [Raw pairs](r20/run/samples.csv)

| App / 8 MiB | Native size | C size | Native wall | C wall |
|---|---:|---:|---:|---:|
| CRC-32 | 4,494 B | 14,488 B | 32.23 ms | 26.28 ms |
| Byte/line/word stats | 4,517 B | 14,488 B | 36.12 ms | 17.31 ms |

96 launches; native size wins, both C timings win. The R11 loader still loads GUI libraries for CLI tools.

**[R19-B · Selective filtering and immediate clear](research/R19-B.md)** · [Run Resources](r19b/) · [Raw CPU measurements](r19b/production/windows.csv)

| Live turnover · Debian/Xvfb | R18 | R19-B |
|---|---:|---:|
| Fast typing CPU | 6.743% | 4.000% |
| Slow typing CPU | 10.203% | 3.876% |
| Fast clear to model completion | 112.13 ms | 2.04 ms |
| First row-region pixel change after clear | 143.83 ms | 15.57 ms |

Two CPU windows per condition and five separate display observations per build. The 1% target remains open.

**[R19-A · Search under process turnover](research/R19.md)** — R18 ran 5 filter passes for 16 fast edits and 15 for 16 slower edits. [All eight measurements](r19/run/summary.csv)

**R18 · Native search scheduling** [Study](research/R18.md) · [Reproduce](r18/) · [Raw pairs](r18/run/paired.csv) · [Project goal](GOAL.md)

[![CPU across four paired typing runs](r18/run/typing.svg)](research/R18.md)

| 256 idle workers · Debian/Xvfb | R16 | R18 |
|---|---:|---:|
| Typing CPU | 9.356% | 3.999% |
| Churn CPU | 1.214% | 1.256% |
| Typing PSS | 24.07 MiB | 24.03 MiB |
| Visible startup | 114.40 ms | 117.99 ms |

Four launches per build. Search used less CPU in all four pairs, with a longer wait for settled results. Both median workloads remain above 1% CPU.

**R17 · Real desktop workload scaling** [Study](research/R17.md) · [Native worker and clock reader](r17/) · [Raw data](r17/run/)

[![R17 CPU scaling and memory](r17/run/scaling.svg)](research/R17.md)

| Extra idle workers | R13 Apps CPU | R14 Apps CPU | R16 Apps CPU | R16 PSS | R16 startup |
|---|---:|---:|---:|---:|---:|
| 40 | 0.333% | 0.333% | 0.467% | 22.19 MiB | 106.03 ms |
| 128 | 0.733% | 0.467% | 0.467% | 22.23 MiB | 106.06 ms |
| 256 | 0.667% | 0.600% | 0.600% | 22.29 MiB | 106.30 ms |

All 27 Apps windows were below 1% CPU in the Debian/Xvfb study. The separate R16 interaction test at 256 workers measured **0.792% on Processes, 1.064% during process turnover and 8.426% while typing search queries**. Active filtering deserves further profiling. Physical Ubuntu 26.04 and compositor measurements remain open.

<details>
<summary>R17 reproducibility and limitations</summary>

- [All 27 production measurements](r17/run/samples.csv) · [Medians](r17/run/summary.csv) · [Matched differences](r17/run/paired.csv)
- [Interaction phases](r17/run/interaction.csv) · [Live event trace](r17/run/events.csv) · [Environment](r17/run/environment.txt)
- [Desktop runner](r17/desktop.sh) · [Original binary identities and tests](r17/run/verification.txt)

</details>

**R16 · Native UI invalidation optimization** [Run](r16/) · [Study](research/R16.md) · [Paired CPU](r16/run/summary.csv) · [Native counters](r16/run/counter-summary.csv)

[![R16 CPU comparison with the 1% target](r16/cpu.svg)](research/R16.md)

| 40 sleeping fixtures · three matched triplets | R13 | R14 | R16 |
|---|---:|---:|---:|
| Median active Apps CPU (one core) | 0.417% | 0.333% | 0.500% |
| Median active Processor CPU | 0.417% | 0.500% | 0.417% |
| Highest CPU across six windows | 0.583% | 0.667% | 0.750% |
| Median visible window | 99.48 ms | 99.94 ms | 103.00 ms |
| Native ELF | 72,688 B | 74,660 B | 75,177 B |

R16 met the 1% CPU target in 6/6 active windows and 500 ms startup in 3/3 launches in the Debian/Xvfb fixed-population lab. **Both earlier builds also met the CPU target in this lab.** R16 reduced the measured label setter calls from 87 to 21 (75.86%), but its Apps median CPU was higher than R14; Processor median CPU was lower. Refresh remained approximately 1,001 ms, with search, process churn, pause/resume, all nine views and persistence checks passing. Physical Ubuntu 26.04 verification remains open.

<details>
<summary>R16 evidence and verification</summary>

- [Native bytes and reproduction](r16/README.md) · [Full study](research/R16.md)
- [18 uninstrumented windows](r16/run/samples.csv) · [Matched differences](r16/run/paired.csv) · [24 counter intervals](r16/run/counters.csv)
- [GUI and byte checks](r16/validation.txt) · [Refresh/search trace](r16/run/events.csv) · [Churn trace](r16/run/churn.csv)
- [Actual screenshots](r16/evidence/) · [Hash manifest](r16/SHA256SUMS) · [Environment](r16/run/environment.txt)
- [Excluded incomplete observer attempt](r16/aborted/)

</details>

**R15 · Native performance profiling** [Study](research/R15.md) · [Native probes](r15/) · [Sparse measurements](r15/run/summary.csv) · [40-process pilot](r15/load/summary.csv)

[![R15 main-thread CPU per live interval](r15/scopes.svg)](research/R15.md)

| Three paired trials · sparse process population | R13 Apps | R14 Apps | R13 Processor | R14 Processor |
|---|---:|---:|---:|---:|
| Median unchanged process CPU (one core) | 0.333% | 0.303% | 0.667% | 0.606% |
| Mean main-thread CPU / live interval | 3.664 ms | 2.835 ms | 4.660 ms | 5.235 ms |
| Sampling tick CPU / live interval | 1.310 ms | 0.819 ms | 0.842 ms | 1.187 ms |
| Between-tick CPU share | 64.23% | 71.11% | 81.94% | 77.33% |

Separate 40-sleeper pilot (one pair): Apps process refresh grew from 0.346 to 1.086 ms in R13 and from 0.185 to 1.064 ms in R14. The between-tick residual still dominated. R15 is profiling, not a faster production build. These are short Debian/Xvfb measurements, not a verified Ubuntu desktop target or exclusive GTK/rendering attribution.

<details>
<summary>Reproduction and evidence · 92 live intervals, 16 control windows</summary>

- [Direct machine-byte probes and reproduction](r15/README.md)
- [Scope definition, disjoint timings and overlapping callbacks](research/R15.md)
- Sparse population: [raw intervals](r15/run/frames.csv) · [controls](r15/run/controls.csv) · [environment](r15/run/environment.txt)
- Fixture population: [raw intervals](r15/load/frames.csv) · [controls](r15/load/controls.csv) · [environment](r15/load/environment.txt)
- [Calibration](r15/calibration.csv) · [Validation](r15/validation.txt) · [Hashes](r15/SHA256SUMS)
- [R13 capture](r15/evidence/r13-processor.png) · [R14 capture](r15/evidence/r14-processor.png)

</details>

**R14 · Native event-driven runtime** [Experimental build](r14/) · [Study](research/R14.md) · [Event trace](r14/run/events.csv)

| Active Apps · six pairs | R13 | R14 |
|---|---:|---:|
| Median CPU (one core) | 1.438% | 1.937% |
| Median visible window | 373.54 ms | 496.86 ms |
| Median PSS | 22.21 MiB | 22.23 MiB |
| Median RSS | 23.69 MiB | 23.71 MiB |
| Executable | 72,688 B | 74,660 B |

R14 median CPU was 34.8% higher and median startup time was 33.0% higher than the paired R13 baseline. R14 opened in under 500 ms in 3/6 launches. No launch met both limits together. The 1% CPU target remains open. The one-second sampler stops during pause. Search filters the frozen list without a fresh process scan. These measurements use a fresh Debian/Xvfb session.

**R13 · Native startup optimization** [Run R13](r13/) · [Study](research/R13.md) · [Raw measurements](r13/run/samples.csv)

| Apps · six measured pairs | R12 | R13 | R13 result |
|---|---:|---:|---|
| Median window visibility | 573.15 ms | 444.79 ms | Below 500 ms in 4/6 |
| Median CPU, one core | 3.188% | 2.937% | Below 2% in 1/6 |
| Median PSS | 23.52 MiB | 22.22 MiB | Before secondary tabs |
| Median RSS | 25.03 MiB | 23.70 MiB | Before secondary tabs |
| ELF | 68,605 B | 72,688 B | +4,083 B |

Fresh Debian/Xvfb measurements. R13 reached both limits together in one of six launches. The first secondary page request incurred a median 35.95 ms of deferred construction in a separate [timing series](r13/run/phases.csv).

**R12 · Native CPU optimization** [Run the monitor](r12/) · [Study and limitations](research/R12.md) · [All six pairs](r12/run/summary.csv)

| Apps view · six pairs | R11 | R12 | R12 target |
|---|---:|---:|---|
| Median CPU (one core) | 4.2497% | 1.9995% | <2% · borderline |
| Median window visibility | 714 ms | 867 ms | <500 ms · missed |
| Desktop executable | 67,144 B | 68,605 B | — |

R12 median CPU was 52.9% lower and median startup time was 21.5% higher than the paired R11 baseline. R12 was below 2% CPU in 3/6 launches and below 500 ms in 1/6. Both limits were met together in 0/6. The CPU median is within one measurement tick of 2%. These are fresh Debian/Xvfb runs with one-second refresh.

**R11 · Resources for Linux** [Run the monitor](r11/README.md) · [Component library](r11/lib/README.md) · [Performance study](research/R11.md)

[![R11 Resources with the Apps table and live sidebar](r11/evidence/dark.png)](r11/README.md)

| Desktop ELF | Terminal ELF | Apps median RSS | Processes CPU |
|---:|---:|---:|---:|
| 67,144 bytes | 7,861 bytes | 53.39 MiB | 6.10% of one core |

Measured on Debian 13 under Xvfb. [Apps](r11/evidence/groups.png) · [Processor](r11/evidence/overview.png) · [Process table](r11/evidence/processes.png) · [All screenshots](r11/evidence/)

#### [Ubuntu Resources vs R11 · paired benchmark](benchmarks/r11-resources/)

| Apps view · six pairs | Ubuntu Resources 1.10.2-0ubuntu3.1 | R11 |
|---|---:|---:|
| Main executable (decimal MB) | 4.820480 | 0.067144 |
| Median PSS (MiB) | 81.46 | 32.33 |
| Median summed RSS (MiB) | 91.79 | 32.90 |
| Median CPU (% of one core) | 1.94% | 5.75% |
| Median launch to visible window | 1,691 ms | 1,088 ms |

Same Debian 13 Xvfb session with Ubuntu 26.04 binaries and a mixed library environment. Ubuntu's sidebar remained empty. R11 showed more groups and used more CPU in all six pairs. Native Ubuntu desktop verification remains open. [Samples and screenshots](benchmarks/r11-resources/README.md#what-was-actually-running)

**R10 · AI Native Application SDK** [Run locally](r10/README.md) · [Authoring contract](r10/contract.txt) · [Results](research/R10.md)

[![Tally session counter](r10/tally.png)](r10/tally.z)

**R9 · One runtime, four applications** [Try the native packer](r9/README.md) · [AI instructions](r9/AUTHORING.md) · [Study](research/R9.md)

| [Ink · text counter](r9/ink.png) | [Thermo · temperature converter](r9/thermo.png) |
|---|---|
| ![Two lines in Ink](r9/ink.png) | ![Room temperature in Thermo](r9/thermo.png) |

**PZ-004 · Tasks** [Run locally](r8/README.md) · [R8 paper](research/R8.md) · [Read the byte map](r8/ABI.md)

[![PZ-004 showing task priorities, dates and completion controls](r8/dark.png)](experiments/PZ-004.md)

<details>
<summary>PZ3 · Ubuntu desktop evidence</summary>

[![PZ3 editing Bengali and English on Ubuntu 26.04](experiments/screenshots/pz3-ubuntu-26.04.webp)](experiments/PZ-003.md#ubuntu-2604-desktop)

**PZ3 on Ubuntu 26.04** · 14 files verified · Bilingual document opened · [View the terminal record](experiments/pz3-ubuntu-26.04.txt)

</details>

## Applications

[Zero Browser](os44af1/README.md) v37 is a signed 162,263-byte application. Native DBES links selected integer closures into the existing browser runtime. [Evidence](research/R44-AF1.md) · [Previous version](os44ae6/README.md)

![ELF sizes in KiB for PZ-001, PZ-002, PZ3 and PZ-004 are 2.5, 6, 32 and 24](research/figures/apps.svg)

| Application | ELF bytes | What has been verified |
|---|---:|---|
| [PZ-001 · Addition](experiments/PZ-001.md) | 2,560 | 127 terminal cases and desktop addition |
| [PZ-002 · Calculator](experiments/PZ-002.md) | 6,144 | 430 keypad sequences, GTK controls and keyboard input |
| [PZ3 · Text editor](pz3/README.md) | 32,768 | 20 GUI checks under Debian Xvfb, plus Ubuntu installation and launch |
| [PZ-004 · Tasks](experiments/PZ-004.md) | 24,576 | Eight GUI groups per method and a second board with a different filter |

File sizes exclude shared libraries. The programs do different work. A smaller executable alone says little about the time or tokens needed to generate it.

<details>
<summary><strong>PZ3</strong> · Explore the editor, dependency footprint and recovery tests</summary>

| [Light theme](pz3/light.png) | [Save As](pz3/save-as.png) |
|---|---|
| ![Light theme](pz3/light.png) | ![Path dialog](pz3/save-as.png) |

Each tab has its own document and edit history. The editor supports search, replacement, undo, redo, fonts, zoom and line numbers. Changed text is cached as plaintext drafts every three seconds when recovery is enabled. Use copies of non-sensitive files.

| Ubuntu measurement | Size | What was measured |
|---|---:|---|
| Editor | **32 KiB** | Executable alone |
| Download | 813 kB | Two GtkSourceView packages |
| Additional dependency space | **4,974 kB** | APT estimate for installing those packages |

Download and installed sizes describe the same packages at different stages. Existing libraries were excluded. Total runtime footprint remains unknown.

```mermaid
flowchart LR
    A["Install GtkSourceView 4"] --> B["Verify 14 files"]
    B --> C["Open field-notes.txt"]
    C --> D["Check bilingual rendering"]
```

On Debian, all three drafts survived two forced exits. Ubuntu testing has yet to cover recovery, Save As, replacement and undo/redo. The Ubuntu display protocol was unrecorded.

[Ubuntu experiment](experiments/PZ-003.md) · [Debian procedure](pz3/TESTS.md) · [20 checks](pz3/results.txt) · [Dark theme](pz3/preview.png) · [Editor bytes](pz3/pz3.hex)

</details>

## Run

Use an isolated Linux x86-64 test desktop with GTK 3 and glibc 2.34+. Review experimental binaries before running them as an ordinary user. From the repository root, verify the files and choose one application.

```sh
sha256sum -c SHA256SUMS
./pz001/calculator
./pz002/calculator
(cd r8 && sha256sum -c SHA256SUMS && ./todo)
(cd pz3 && sha256sum -c SHA256SUMS && ./pz3 field-notes.txt)
```

If the editor needs GtkSourceView 4, install it on Ubuntu and retry from the repository root.

```sh
# Ubuntu, if GtkSourceView 4 is missing
sudo apt install libgtksourceview-4-0
cd pz3
sha256sum -c SHA256SUMS && ./pz3 field-notes.txt
```

<details>
<summary>Calculator controls and terminal checks</summary>

PZ-001 accepts one to nine unsigned decimal digits per field. Clear resets both fields. PZ-002 handles decimals, sign changes, percentages and four arithmetic operations from left to right. Use Enter for equals, Backspace to correct and Escape to clear.

```sh
./pz001/calculator 25 15     # Result: 40
./pz002/calculator '7/2='    # 3.5
python3 tests/check.py
python3 tests/pz002.py
```

The command-line checks use the same installed libraries as the GUI.

</details>

## Studies

| Stage | Question | Short answer |
|---|---|---|
| [R1](#r1) | Can literal bytes drive a desktop GUI? | Addition works through GTK and the terminal. |
| [R2](#r2) | How does a larger calculator compare with C? | The ELF was smaller than four tested C builds. |
| [R3](#r3) | How should generation be measured? | A paired engine is ready. The hosted study is open. |
| [R4](#r4) | Which representation costs fewer tokens? | Results vary by encoding, task and model. |
| [R5](#r5) | Can a neural model emit complete programs? | It succeeded on a bounded task. Training is paused. |
| [R6](#r6) | Can existing AI systems use a shared protocol? | A local bridge and native inspection CLI exist. Integration work continues. |
| [R7](#r7) | Does a learned byte dictionary transfer? | Exact reconstruction, mixed text costs. |
| [R8](#r8) | Can an existing AI reuse native components? | Two board variants, local SDK test and three-way comparison. |
| [R9](#r9) | Can the runtime leave the board behind? | Two CLI and two GTK applications share a 4 KiB core. |
| [R10](#r10) | Can local address resolution shorten AI output? | Three byte-identical comparisons with 5.0–72.4% fewer stored tokens. |
| [R17](research/R17.md) | How do process counts and interaction change CPU use? | 27 launch windows, three populations, live typing and churn. |
| [R16](research/R16.md) | Can redundant native GUI updates be suppressed? | Exact label, renderer and graph checks; measured call reductions, mixed comparative CPU. |
| [R15](research/R15.md) | Where is native GUI CPU spent? | Native thread CPU probes, unchanged controls, sparse and fixed-population trials. |
| [R11](#r11) | How much does a live native GUI cost? | Shared components, nine views, SQLite persistence and measured CPU and RAM. |

R1 and R2 are navigation labels for the original PZ-001 and PZ-002 studies. **PZ3 is an application. R3 is the benchmark engine.** No general hosted-model speed or cost advantage has been demonstrated.

## R1

### A desktop application from literal bytes

The addition calculator uses one parser and arithmetic routine for two ways of entering numbers. The chart counts bytes in each file region, including padding.

![PZ-001 byte map. Loader metadata and API names with UI text each occupy 768 bytes](research/figures/r1.svg)

```mermaid
flowchart LR
    A["ELF entry"] --> B["GTK fields"]
    A --> C["Two arguments"]
    B --> D["Validate digits and add"]
    C --> D
    D --> E["GUI label or stdout"]
```

| Interface | Input | Evidence |
|---|---|---|
| Desktop | Two fields, Add and Clear | Ubuntu addition confirmed. Virtual display also tested invalid input. |
| Terminal | Two arguments | 127/127 cases passed. Entering 25 and 15 returned 40. |

<details>
<summary>Inspect the Ubuntu screenshot, byte layout and verification tools</summary>

![PZ-001 on Ubuntu 26.04](experiments/screenshots/pz-001-ubuntu-26.04.webp)

[calculator.hex](pz001/calculator.hex) is the editable byte image. Each line gives a hexadecimal file offset and literal bytes. Gaps are zero bytes. The ELF header, program headers, relocation, instructions, branch offsets and data addresses were specified directly. A byte writer copied the bytes, and a hex dump utility encoded API names. Disassembly and test runs informed manual byte corrections. No application source, assembler, compiler or build-time linker was used for this artifact.

Linux loads the existing system libraries at runtime. GTK draws the widgets. The calculator implements input validation, addition and event handling in its own machine code. Python is used only for independent verification and measurement. This prototype uses fixed addresses, has no PIE, and is experimental.

| File offset | Contents |
| --- | --- |
| 0000–02ff | ELF metadata and dynamic loader information |
| 0300–04ff | Symbol lookup, mode selection and GTK window setup |
| 0500–059f | Add and Clear callbacks |
| 05a0–066f | Decimal parser, sum and result formatting |
| 0670–06ff | Terminal mode and process exit |
| 0700–09ff | API names and interface text |

Inspect the sectionless file with `readelf -l -d pz001/calculator` and `objdump -D -b binary -m i386:x86-64 --start-address=0x300 --stop-address=0x47d pz001/calculator`. Restart disassembly at each routine boundary to skip padding.

[Experiment](experiments/PZ-001.md) · [Terminal tests](tests/check.py) · [GUI tests](tests/gui.py) · [Desktop record](experiments/PZ-001.md#ubuntu-2604-desktop-test)

</details>

## R2

### A four-operation calculator against C

All five builds passed the same 430 terminal sequences. The direct ELF was **65.94% smaller** than the standard build and **28.36% smaller** than the smallest C build tested.

![PZ-002 direct ELF is 6,144 bytes. C builds range from 8,576 to 18,928 bytes](research/figures/r2.svg)

```mermaid
flowchart LR
    A["Calculator behavior"] --> B["Literal ELF bytes"]
    A --> C["C source and header"]
    C --> D["Four GCC builds"]
    B --> E["Same 430 sequences"]
    D --> E
    E --> F["Compare file sizes"]
```

| Build | ELF bytes | Direct ELF reduction |
|---|---:|---:|
| Direct | 6,144 | Reference |
| Compact C | 8,576 | 28.36% |
| Stripped C | 14,800 | 58.49% |
| Standard C | 18,040 | 65.94% |
| Small profile C | 18,928 | 67.54% |

<details>
<summary>View the calculator, build settings, source and size measurements</summary>

![PZ-002 on Ubuntu 26.04 showing the keypad and pending multiplication](experiments/screenshots/pz-002-ubuntu-26.04.webp)

Eight repository checksums matched at the time of this Ubuntu run. The size comparison excludes GTK and other shared libraries. Each C build uses its own settings, so the baseline matters.

[Desktop record](experiments/PZ-002.md#ubuntu-2604-desktop-test) · [Build settings](experiments/PZ-002.md#executable-size-comparison) · [C source](benchmarks/pz002-size/calculator.c) · [Script](benchmarks/pz002-size/compare.sh) · [Size CSV](benchmarks/pz002-size/results.csv) · [Machine bytes](pz002/calculator.hex)

</details>

## R3

### A fair test of generation cost

**Planned budget per method.** Each of 30 pairs starts with one C attempt and one direct attempt. Two optional retries per method per pair give a ceiling of 90 attempts per method. These are protocol limits. No completed hosted trial count is implied.

![Per method, 30 initial attempts plus up to 60 retries give a maximum of 90](research/figures/r3.svg)

```mermaid
flowchart TD
    A["Freeze model, host, task and budgets"] --> B["Alternate order across pairs"]
    B --> C["C source to compiler"]
    B --> D["Literal hex to byte writer"]
    C --> E["Isolated terminal and GUI tests"]
    D --> E
    E --> F["Record usage, time and failures"]
```

| Control | C method | Direct method |
|---|---|---|
| Output | C source | Complete offset-addressed ELF bytes |
| Preparation | Host compiler | Write bytes and fill gaps |
| Workload | PZ-001, fresh context | Same task, fresh context |
| Acceptance | All functional tests | Same tests |
| Attempt cap | 3 per pair | 3 per pair |

<details>
<summary>How failures, missing records and time enter the calculation</summary>

Divide all observed token spending for a method by its successful builds. Include retries and failed runs. If no build passes, cost per success is undefined. Report missing usage separately. Keep provider request time separate from elapsed time through preparation and validation.

[Method](METHODOLOGY.md) · [Engine](benchmarks/README.md#automated-r3-engine) · [Runner](benchmarks/run.py) · [CSV template](benchmarks/data/template.csv) · [Report code](benchmarks/report.py)

</details>

## R4

### When does binary representation help?

PZ-002 was smaller on disk, yet expressing its bytes in editable hex took **4,711 text tokens** against **1,949** for C and its header. Even the compressed copy stream took 2,468 tokens after Base64 transport.

![Offline o200k_base counts for C, Base64 copy stream, Base64 ELF and editable hex](research/figures/r4.svg)

```mermaid
flowchart LR
    A["PZ-002 ELF"] --> B["Hex or Base64"]
    A --> C["PZN1 copy IDs"]
    C --> D["Pack and encode as Base64"]
    B --> E["Count text tokens"]
    D --> E
    F["C and header"] --> E
    C --> G["Restore and compare bytes"]
```

| Same calculator, different units | C and header | Direct representation |
|---|---:|---:|
| Saved text, o200k_base | 1,949 | 4,711 in hex |
| Saved text, o200k_base | 1,949 | 3,389 in Base64 |
| PZN1 copy profile, native IDs | 1,616 | 1,248 |
| Text transport, o200k_base | 1,949 plain | 2,468 packed copy as Base64 |

A native ID is one entry in a custom vocabulary. A text model can spend several tokens spelling that ID. These offline counts cannot reconstruct historical API usage.

<details>
<summary><strong>R4-A to R4-D</strong> · Saved representations, drafting and learned recall</summary>

| Study | Measurement | C | Direct | Interpretation |
|---|---|---:|---:|---|
| [A](benchmarks/r4a/README.md) | Saved text tokens | 1,949 | 4,711 | Same o200k_base tokenizer, editable hex |
| [B](research/evidence/reports/PZ-002-R4B.md) | First draft tokens | 1,382 | 2,859 | One pair, C first. Draft intervals were 31.499 and 62.466 seconds. |
| [C](research/evidence/reports/PZ-002-R4C.md) | Final text tokens | 1,382 | 4,790 | Reference-assisted reproduction. The 1,569 IDs were typed as text. |
| [D](research/evidence/reports/PZ-002-R4D.md) | Model payload tokens or IDs | 1,382 | 1,150 | Known target. Median generation was 104.68 and 88.54 ms. |

The fixed native vocabulary used 1,761 IDs for PZ-002. Backward references reduced that to 1,248 while preserving all bytes. The later recall studies use a separate calculator build.

[Offline CSV](benchmarks/r4a/results.csv) · [Counter](benchmarks/r4a/count.py) · [Native tokenizer](benchmarks/native/README.md) · [Native results](benchmarks/native/results.csv) · [Transport CSV](benchmarks/native/transport.csv)

</details>

<details>
<summary><strong>R4-E to R4-J</strong> · Unseen combinations, shared runtimes and standalone generation</summary>

Each row compares C tokens with native IDs for its own workload. Times are median generation times. The rows use different tasks and generators.

| Study | Workload | C | Native | C / native median |
|---|---|---:|---:|---|
| [E](research/evidence/reports/Project-Zero-R4E.md) | 15 held-out compositions | 998 | 1,390 | 1.556 / 2.217 ms |
| [F](research/evidence/reports/Project-Zero-R4F.md) | 15 compact utilities with shared runtime | 204 | 140 | 0.2438 / 0.1806 ms |
| [G](research/evidence/reports/Project-Zero-R4G.md) | Six GUI apps with shared runtime | 108 | 172 | 0.2476 / 0.4650 ms |
| [H](research/evidence/reports/Project-Zero-R4H.md) | Known standalone calculator, full C | 1,382 | 1,135 | 141.720 / 100.892 ms |
| [I](research/evidence/reports/Project-Zero-R4I.md) | 12 held-out standalone compositions | 492 | 624 | 3.557 / 4.148 µs |
| [J](research/evidence/reports/Project-Zero-R4J.md) | Six successful example-driven programs | 423 | 421 | 9.8575 / 10.2877 ms |

- F and G generate only the part outside the shared runtime. G passed 647 GUI checks per method.
- H reproduced a known 5,888-byte ELF. Compact C took 1,232 tokens and 106.673 ms.
- J used symbolic search. Both methods solved 6 of 7 tasks. One exceeded the budget. The superseded run is excluded.

[Raw tables](research/evidence/data/) · [GUI capture](research/evidence/archives/Project-Zero-R4G-GUI.png) · [Archives and superseded run](research/evidence/README.md)

</details>

<details>
<summary>Negative result · Qwen3 0.6B streaming pilot</summary>

Neither request produced a working calculator. The C request used 1,112 tokens and the ELF request used 947, but the latter returned C text. There was no successful application against which to measure cost. [Pilot report](research/evidence/reports/PZ-002-Qwen3-Cloud.md)

</details>

## R5

### Can a trained network emit an entire executable?

**Training paused.** Two networks saw structured sequences of known operations. The native model generated correct executables for all 12 held-out combinations. The C model succeeded on six. The input order favored native generation, and the model received the algorithm steps explicitly.

![Native model solved 12 of 12 held-out tasks and the C model solved 6](research/figures/r5.svg)

```mermaid
flowchart TD
    A["Structured sequence of 1 to 7 operations"] --> B["Native network"]
    A --> C["C network"]
    B --> D["Complete ELF tokens and structural checks"]
    C --> E["Source tokens, grammar check and GCC"]
    D --> F["144 cases per runnable program"]
    E --> F
```

| Measure | C model | Native model |
|---|---:|---:|
| Correct programs, all tasks | 6/12 | 12/12 |
| Rejected before execution | 5 | 0 |
| Payload plus end markers, six matched successes | 432 | 426 |
| Median inference, matched successes | 0.7130 ms | 0.5969 ms |
| Mean inference, matched successes | 1.0220 ms | 1.0370 ms |

The native median was lower while the mean was slightly higher. These small models predict positions in parallel. The measurements do not establish a speed advantage for hosted language models.

<details>
<summary>Training split, correctness checks and reproducibility files</summary>

| Design | Recorded setting |
|---|---|
| Dataset | 6,618 training, 368 validation, 12 held-out specifications |
| Architecture | Two 192-unit ReLU layers per model with position-specific outputs |
| Training | 40 epochs each. Validation selected epoch 39 for C and 21 for native. |
| Evaluation | 30 paired forward passes per algorithm. Repeated passes measure timing on the same tasks. |
| Failure accounting | Five C outputs failed structural checks. One runnable C program passed only 11 of 144 cases. |

The matched comparison includes only the six tasks where both methods succeeded. Each passed 864 checks on that subset. Generating arbitrary GUI programs from everyday language remains an open question.

[Full report](research/evidence/reports/Project-Zero-R5.md) · [Results](research/evidence/data/Project-Zero-R5-results.csv) · [Trials](research/evidence/data/Project-Zero-R5-trials.csv) · [Original bundle](research/evidence/archives/Project-Zero-R5.zip)

</details>

## R6

### Connecting existing AI systems to native tools

The active framework has two working parts. A Python reference bridge exposes local tools over MCP or JSON. A separate **4,096-byte native CLI** inspects files using Linux system calls. Neither component alone demonstrates end-to-end AI application generation.

![All 41 CLI checks passed. Expected exit codes 0, 1, 2 and 3 occurred 24, 4, 6 and 7 times](research/figures/r6.svg)

The chart groups tests by **expected exit code**. All 17 nonzero responses were intentional, including unequal files, unsupported headers, invalid arguments and I/O errors.

```mermaid
flowchart TD
    A["MCP or JSON client"] --> B["Python reference bridge"]
    B --> C["Protocol tools"]
    D["Local file"] --> E["Native Linux CLI"]
    E --> F["Inspect, size, compare or export hex"]
    C -.-> G["Planned native decoder and validator"]
    G -.-> H["Planned isolated application tests"]
```

| Capability | Reference bridge | Native CLI |
|---|---|---|
| Runtime | Python 3.11+ | Linux x86-64 syscalls |
| Entry point | MCP stdio or JSON | Shell command |
| Evidence | Four SDK/transport test groups passed | 41/41 CLI checks |
| Remaining work | Desktop client acceptance | Byte records, full ELF validation and native MCP |

<details>
<summary>Run the CLI, inspect test exits and follow the integration plan</summary>

```sh
cd framework/native
sha256sum -c SHA256SUMS
./project-zero doctor
./project-zero contract
./project-zero inspect ../../pz002/calculator
./project-zero compare ../../binary/pz002 ../../pz002/calculator
```

| Expected exit | Meaning | Passed |
|---|---|---:|
| 0 | Successful operation | 24 |
| 1 | Different files or unsupported header | 4 |
| 2 | Usage error | 6 |
| 3 | File or I/O error | 7 |

The CLI reads files without executing them. Header recognition alone cannot establish that an executable is safe or structurally complete. The local bridge does not require a rented server. The SDK replayed the existing 6,144-byte calculator and emitted a settings warning. Codex and Claude Desktop acceptance remains pending.

[CLI](framework/native/project-zero) · [Byte map](framework/native/README.md) · [41 test records](framework/native/results.tsv) · [Connect a host](framework/CONNECT.md) · [Protocol](framework/PROTOCOL.md) · [Framework roadmap](framework/README.md)

</details>

## R7

### Automatic byte dictionary

[Dictionary lab](framework/dictionary/README.md) · [Source lock](framework/dictionary/sources.json) · [Five measurements](framework/dictionary/results.csv)

```mermaid
flowchart LR
    A["Approved ELF samples"] --> B["Shared byte windows"]
    B --> C["256 local entries"]
    C --> D["Lookup and expand"]
    D --> E["Compare every byte"]
```

| Held-out sample | Plain records | With dictionary | Difference in text tokens |
|---|---:|---:|---:|
| PZ3 | 17,759 | 17,636 | −123 |
| External ELF | 6,247 | 6,283 | +36 |

<details>
<summary>What the dictionary measures</summary>

Five files round-tripped. The table compares compact saved manifests under o200k_base, including the dictionary digest and excluding lookup traffic. The training corpus comprised two calculators and the CLI. Shared byte strings include data as well as instructions. The Python reference decoder and MCP tests are separate from R8.

[Results and constraints](framework/dictionary/README.md) · [Checks](framework/dictionary/checks.txt)

</details>

## R8

### Reusing a board runtime

[Research paper](research/R8.md) · [Desktop guide](r8/README.md) · [Three-way test log](r8/gui-results.txt) · [Reading list](r8/books.png)

```mermaid
flowchart LR
    A["Board JSON"] --> B["333-byte object"]
    B --> C["768-byte native writer"]
    D["24 KiB static core"] --> C
    C --> E["24 KiB standalone ELF"]
```

| Preparation from saved inputs | Median over 30 runs | Output ELF |
|---|---:|---:|
| GCC with C control | 932.46 ms | 18,848 B plus 4,947 B in UI assets |
| Restore complete hex | 3.66 ms | 24,576 B |
| Apply packed board object | 1.49 ms | 24,576 B |

<details>
<summary>How much work does the local core already contain?</summary>

The template came from the finished application and supplies almost all logic. The 158-token description is specific to this board family. It is not a measure of model usage. Exports and raw bytes matched exactly. The SDK connected locally. Live desktop client testing is open.

[ABI](r8/ABI.md) · [Native output](r8/todo) · [Timing CSV](r8/timings.csv) · [R8-A through R8-H](research/R8.md)

</details>

## R9

[Study](research/R9.md) · [Native runtime](r9/) · [ABI](r9/ABI.md) · [Test log](r9/results.txt)

| App | App bytes | Linux ELF bytes | Test |
|---|---:|---:|---|
| Hello | 70 | 4,166 | Greeting |
| Count | 320 | 4,416 | Binary stream and LF count |
| Ink | 4,096 | 8,192 | Live text changes and clear |
| Thermo | 4,096 | 8,192 | Four temperature points |

<details>
<summary>How much is shared?</summary>

The 8 KiB native packer includes the 4 KiB runtime. Only the two ELF length words change in the prefix. Each app supplies its own x86-64 instructions. GTK 3 and libc are system dependencies excluded from the sizes. The CLI apps need these libraries but no display. A model must supply valid native bytes. The runtime has no natural-language interpreter.

</details>

## R10

[Native SDK](r10/README.md) · [Research](research/R10.md) · [Test log](r10/results.txt)

| Same executable | R9 hex tokens | R10 tokens | Local SDK time, median |
|---|---:|---:|---:|
| Hello | 62 | 38 | 0.602 ms |
| Count | 200 | 190 | 0.499 ms |
| Tally | 2,043 | 564 | 0.879 ms |

<details>
<summary>What did the experiment measure?</summary>

Offline o200k_base counts cover saved input text only. The SDK resolves names, branches and event records. [90 paired packaging measurements](r10/times.csv) include process startup and output collection. They do not measure model generation. Two of three R10 medians were slower than R9.

</details>

## R11

[Resources](r11/) · [Study](research/R11.md) · [Raw samples](r11/timings.csv) · [Rebuild checks](r11/results.txt)

| View | CPU, one core | Median RSS KiB | Median PSS KiB |
|---|---:|---:|---:|
| Apps | 4.01% | 54,672 | 33,666 |
| Processes | 6.10% | 54,720 | 33,704 |
| Processor | 3.98% | 54,772 | 33,746 |
| Paused on Processor | 0.64% | 54,836 | 33,808 |

<details>
<summary>What is outside the 67,144-byte file?</summary>

GTK 3, SQLite and libc are shared dependencies. The lab resolved 64 library and loader paths totaling 33,176,216 bytes on disk. Hardware sensors were unavailable in the test container. Physical Ubuntu validation remains open.

![Live process list](r11/evidence/processes.png)

</details>

## Next experiments

| Milestone | What would count as progress? |
|---|---|
| PZ-004 · Follow-up | Freeze the runtime and compare reuse against an equally prepared C library on an independent workload. |
| PZ-005 · Maintenance | Publish before-and-after bytes for a repair and a feature, including regression tests. |
| PZ-006 · Larger application | Verify persistent state across multiple windows. |
| PZ-007 · Generation and repair | Record every attempt and require review before release. |

[Completion criteria](ROADMAP.md) · [Research profile](RESEARCH.md) · [Historical evidence](research/evidence/README.md) · [Reproduction guide](REPRODUCIBILITY.md)

<details>
<summary>Repository guide</summary>

| Area | Contents |
| --- | --- |
| [PZ3](pz3/) · [framework](framework/) | Editor, local bridge and standalone CLI |
| [PZ-002 binary](binary/pz002) · [machine code](machine-code/pz002.hex) · [pz002](pz002/) | Four-operation calculator and editable byte image |
| [binary](binary/pz001) · [machine-code](machine-code/pz001.hex) · [pz001](pz001/) | Executable, editable byte image and original paths checked for parity |
| [architecture](architecture/) · [ui](ui/) | ELF layout, memory map and interaction contract |
| [research](research/) · [prompts](prompts/) · [experiments](experiments/) | Publication policy, prospective tasks and recorded findings |
| [verification](verification/) · [tests](tests/) | Literal byte decoder, integrity and functional checks |
| [benchmarks](benchmarks/) · [methodology](METHODOLOGY.md) | Automated R3 benchmark engine, paired trial protocol, [CSV template](benchmarks/data/template.csv) and reports |
| [history](history/) · [changelog](CHANGELOG.md) | Binary revisions and project changes |
| [brand](brand/) · [licenses](licenses/) | Logo, usage policy and full license texts |

</details>

## Licensing and participation

[Apache-2.0](LICENSE) covers software. [CC BY 4.0](licenses/CC-BY-4.0.txt) covers new research documents and prompts. [CC0 1.0](licenses/CC0-1.0.txt) applies to designated original data. Read the [license map](licenses/README.md) for prior material, exceptions and branding. [Archived studies](research/evidence/README.md) preserve negative and inconclusive results alongside successful runs.

[How to contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Notice](NOTICE) · [Citation](CITATION.cff)
