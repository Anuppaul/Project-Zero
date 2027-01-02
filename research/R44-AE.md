# R44-AE · JavaScript callbacks and website compatibility

2 January 2027 · [Reproduce v31](../os44ae/README.md) · [Previous profile](R44-AD.md)

**Partial milestone.** A private interactive page now filters data and updates its DOM from JavaScript served over HTTPS. Google Search results and general modern website support remain open.

## What a user saw

| Action in Zero Browser | Outcome | Evidence |
|---|---|---|
| Open google.com and type saturn | Google form rendered in passive HTML mode. The homepage contained 92,464 decoded bytes. | [Input](../os44ae/google-entry.png) |
| Submit the form | The final URL was `https://www.google.com/search?q=saturn`. The HTTP 200 response contained 94,836 decoded bytes and an enable-JavaScript retry link. No results or onward click verified. | [Reply](../os44ae/google-query.png) · [Run](../os44ae/google.log) |
| Enter example domain in the address bar | Brave returned Example Domains. Two clicks through the provider confirmation reached IANA. | [Results](../os44ae/follow-results.png) · [Destination](../os44ae/follow-opened.png) · [Run](../os44ae/follow.log) |
| Open Wikipedia and MDN | Each displayed its own text marker in passive mode. No interactive behavior established. | [Wikipedia](../os44ae/sites-wikipedia.png) · [MDN](../os44ae/sites-mdn.png) |
| Open www.w3.org | No complete page display. The test recorded UI state 7 and zero received bytes. Cause unresolved. | [Run](../os44ae/sites.log) |
| Follow the first website link on CERN | Page navigation, scrolling and history restoration worked. The run also checked a public article and permission revocation. | [Run](../os44ae/verify.log) |

The browser continues to select the [v30 passive renderer](../os44ae/portable44ae.py) for Google's markup. This path disables scripts and remote assets. The new JavaScript features therefore do not execute Google's scripts on this path. The [active engine probes](../os44ae/coverage.log) also expose independent gaps including global window properties, prototype construction, immediate function expressions, counted loops and exception handling. The probes use small generated examples. They do not establish which feature would be sufficient for Google. An acceptance run still needs a normal live query, visible results, a click to the advertised destination and a return to the results.

## Interactive page

[![Filtered guest timetable](../os44ae/tideway-available.png)](../os44ae/tideway-available.png)

The [private test site](../os44ae/tideway44ae.py) delivered one HTML document, one stylesheet and one JavaScript file. A random input of 42 plus another nine seats yielded 51. The guest computed that sum independently with a map and reduction and with an iteration. Filtering changed four departures to two and Belur to Howrah. A second click restored the original values. The guest requested no further resources.

The first trial failed during `if (full)` because the earlier predicate parser assumed an integer. A host replay narrowed the failure to the conditional after a successful boolean callback. The revised [typed comparisons](../os44ae/modern44ae.py) consume boolean, integer, null and string values and handle strict string equality by content. The new signed build passed both clicks. [All three guest states](../os44ae/tideway.log) matched the twelve text values from [an isolated Chromium replay](../os44ae/tidecheck.log) of the same generated assets. This comparison checks text and interaction, without requiring pixel identity between engines.

## Limits and checks

- The [new comparison set](../os44ae/moderncheck.log) matched 336 Chromium outcomes and refused 20 invalid or over-budget inputs. Host native composition and execution took a median 30.46 microseconds and p95 177.18 microseconds on those generated documents. The measurement excludes network and VM startup. The [earlier comparison set](../os44ae/interop.log) matched 224 cases.
- The [Chromium DOM matrix](../os44ae/oracle.log) matched 52/52 fragments and 324/324 crossed tags. The [strict html5lib comparison](../os44ae/compare.log) exited 1 with 51/52 and 303/324. These are selected tests, not a website coverage percentage.
- The first additional site sweep failed a whole-disk equality check. A new run checked the two persistent profile banks separately. Generations 1 and 2 had valid SHA-256 digests, one and two cookie records respectively, and the saved names and values matched response headers for those hosts. The harness checked equality everywhere else and verified catalog, TPM and media state. No cookie contents are in the report.
- The [stored evidence verifier](../os44ae/evidence44ae.py) covers four public sessions with the signed package, seven private TLS trials with disposable issuers and 35 guest frames. The private trials cover [Tideway](../os44ae/tideway.log), [long links](../os44ae/journal.log), [script and history events](../os44ae/interactive.log), [direct TLS and images](../os44ae/direct.log), [concurrent transfer](../os44ae/pair.log), [cache reuse](../os44ae/reuse.log) and [reboot revalidation](../os44ae/journey.log).
- [browser.pzapp](../os44ae/browser.pzapp) is 150,157 bytes. SHA-256 is `e24b086431091063b80bf0f6425b5cbff4b0a55b919b6759d1d75ea19f49abb1`. The [expanded executable](../os44ae/packet.log) is 161,911 bytes. The runtime uses direct x86-64 byte records. Python performs placement, signing and external tests. No compiler or assembler was used.

All VM results are QEMU TCG with an emulated TPM 2.0. Public traffic used the managed network path. Physical devices, KVM endurance, unmediated public trust and production readiness remain unqualified.
