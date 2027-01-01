# Shared Native Component Engine feasibility for Zero Browser

**Decision proposed** · Keep the record-native OS as the authority. Reuse services for operations that need isolation or hardware ownership. Consider mapping immutable, page-aligned code or data into multiple clients only when it measurably reduces physical memory. Keep mutable browser state private. This study adds an external observation tool. It does not implement a browser or a new shared-page loader.

## What the VM actually shares

The [read-only probe](../os43p/sharing43p.py) runs the existing [R36 desktop](../os36/README.md) on two virtual CPUs with the original signed Notes and Goals packages. It reads physical frames from each application's page tables and checks the compositor mappings before and after the GUI exercise. The [observations](../os43p/sharing43p.log) include 94 successful VGA and back-buffer comparisons and the final disk and TPM checks. This separate R36 run is excluded from the R43-P storage totals.

| Observed in the same VM | Notes | Goals |
| --- | --- | --- |
| User page-table root | `0x102000` | `0x10d000` |
| RX code frame | `0x10a000` | `0x115000` |
| Private RW/NX state frame | `0x106000` | `0x111000` |
| Allocated application frames | 11 | 11 |
| Client start in the executable page | 896 | 896 |
| Activation target in the page | 835 | 835 |

The two frame sets are disjoint. The linked 1,810-byte client ranges have identical hashes, while the complete 4,096-byte RX pages have different hashes. The 2,635-byte control painter occurs once in the resident image. [R36 checks](../os36/regress.py) locate the painter in the compositor and check the service page permissions. Applications submit drawing records to that service. Sharing service work is already practical.

**Memory consequence** · Each package uses 3,762 executable bytes, including its copy of the client. Each fits in one private page. Taking the client out would leave 1,952 bytes in each private page. Putting the client on its own shared page would turn two code pages into three, costing another 4 KiB before accounting for any additional metadata. Each existing application already needs its private data, stack and page tables. No physical RAM saving was observed for the duplicated client. The [package format](../os33f/README.md) also reserves a fixed code region, so extracting bytes alone would leave package storage unchanged.

The first candidate for real savings is a larger immutable asset used by several applications, such as a common font table. If four clients would otherwise hold four private copies of the same 16 KiB table, one shared copy would save 48 KiB before overhead. This is a sizing example. Measure new frame counts including the service and page tables before claiming a saving.

## Component boundaries

| Subsystem | Reuse now | Work required for a browser |
| --- | --- | --- |
| Windows, controls and input | [Compositor](../os35/README.md), [GUI SDK](../os36/README.md), [desktop](../os37/README.md) and [2D presentation](../os41/README.md) | Add document scrolling, selection, accessibility, bounded display lists and text shaping tests on real pages. A browser page never receives a display-device capability. |
| Memory | [Per-app frames and heaps](../os33f/README.md) and [task ownership](../os34/README.md) | Add signed component imports, shared frame lifetime accounting and explicit limits. Current per-app code and heap budgets constrain a web renderer. |
| File storage | [Mounted volumes and recovery](../os43p/README.md) | A storage service must enforce profile and origin boundaries, quotas and deletion. Grant a document handle for local HTML. Keep raw volume rights with the service. |
| Networking | [Network device, permissions and authenticated UDP](../os39/README.md) | Build and test a complete HTTP transport, certificate and hostname validation, origin policy and cache partitioning. DTLS with a provisioned peer does not establish general HTTPS compatibility. |
| Parsers and codecs | Reuse native byte operations and validated drawing records where their contracts match | Isolate untrusted image, PDF, font and media decoding. Keep each document's buffers, allocations and faults separate. |
| Web semantics | No qualifying Zero Browser implementation demonstrated here | Build HTML tokenization and tree construction, DOM, CSS cascade and layout, navigation, JavaScript and WebAssembly separately. Each needs its own conformance evidence. |

## Design and acceptance sequence

1. **Start with two consumers.** Give a local HTML viewer and an independent document reader the same bounded text and paint interface. Use a read-only file handle, private document arena and a clipped display list. Test English and Bengali input, malformed documents, resize, scroll, cancellation and clean restart. Reuse the compositor without introducing a new privileged parser.
2. **Measure before changing the loader.** Count distinct 4 KiB frames across application and service roots, executable bytes on disk, per-client heap growth, CPU time and input-to-frame latency. Repeat with one, two and four clients. Report private, shared and total memory separately. Include cold launch and warm reuse.
3. **Pilot one immutable component.** Bind component ID, ABI version, digest, export offsets and page permissions to the signed manifest. Resolve a per-app callback through a private import table. Keep shared executable pages RX, constant data RO/NX and private state RW/NX. Never patch a live shared page. Pin the exact version until every participating CPU releases it. Reject incompatible or revoked imports. Keep old versions alive during a controlled upgrade until their last permitted user exits.
4. **Exercise isolation.** Test worker crash, caller exit during an operation, resource exhaustion, stale handles, version replacement, page write refusal and restart. Require independent frame walks showing the intended shared page and distinct writable state. No client may retain a readable view of another client's private buffers.
5. **Then add web access.** Partition connections and caches by the appropriate network context, origin and credential mode. Isolate sites in separate rendering tasks where required, with bounded authority for each request. Keep DOM, JavaScript heaps, cookies, local storage, history and key material outside any global shared heap.

[Assemblium](https://github.com/abedelez/assemblium) is an architectural reference. No third-party browser source, executable or benchmark result is incorporated into the guest. Browser benchmarks should compare equivalent rendered output and enabled protections. Measure time to a usable first frame and successful interaction, then report compatibility failures alongside timing. See the [Fetch connection rules](https://fetch.spec.whatwg.org/#connections) and [site isolation overview](https://www.chromium.org/Home/chromium-security/site-isolation/) for the distinct network and renderer boundaries.

## Repeat the observation

From the repository root, use the QEMU and software TPM setup for the [R36 tests](../os36/README.md). The first command verifies the linked exports and package locations. The second boots the signed fixtures and reads their live addresses. Physical addresses and timings may differ between runs.

```sh
python3 -B os36/components.py
python3 -B os43p/sharing43p.py
```
