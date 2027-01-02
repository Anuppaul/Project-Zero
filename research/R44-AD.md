# R44-AD · Live HTML forms and search navigation

2 January 2027 · [Browser v30 and reproduction](../os44ad/README.md) · [Previous profile](R44-AC.md)

**Google homepage and GET submission worked. Google search results remain unverified.** A separate search in the address bar reached IANA via Brave. All public sessions used the managed lab proxy.

| Entered or clicked in the guest | Observed outcome | Evidence |
|---|---|---|
| `google.com` | Landed at `https://www.google.com/`, 92,387 decoded bytes. The guest displayed the title and form in HTML mode. | [Home](../os44ad/google-home.png) · [Typing](../os44ad/google-entry.png) |
| `saturn` in Google's form | `https://www.google.com/search?q=saturn` returned HTTP 200 and 95,074 decoded bytes. The response included an enable-JavaScript retry link. No result list was verified. | [Response](../os44ad/google-query.png) · [Log](../os44ad/google.log) |
| `example.com` | The guest displayed the Example Domain text from a 577-byte body. | [Page](../os44ad/google-example.png) |
| `example domain` in the address bar | Brave returned a link titled Example Domains. A second click on the provider confirmation opened `https://www.iana.org/help/example-domains`. The guest checked the address, HTTP 200 and visible text. | [Results](../os44ad/follow-results.png) · [Confirmation](../os44ad/follow-destination.png) · [Page](../os44ad/follow-opened.png) · [Log](../os44ad/follow.log) |
| CERN, its project link, HTTPBin and Brave | Full scroll, history restoration, article text, eight search results for Saturn and Wikipedia destination confirmation. Permission revocation prevented reload. | [Log](../os44ad/verify.log) · [CERN](../os44ad/verify-project.png) · [Results](../os44ad/verify-search.png) |

## Cause and scope

With the v29 package, a public Google response reached the guest but composition failed at phase 23. A host replay of the same body returned failure. A diagnostic run recorded the first inline script at offset 311, length 7,736. The unprefixed host also required a redirect to www. These are distinct from the interstitial after submission. The preliminary multi-site diagnostic later failed its disk equality assertion and is excluded from the successful sessions. No Wikipedia article render is claimed.

The v30 scanner selects a simplified HTML path before those scripts can run. It extracts bounded text, links, GET fields and submit controls. It skips embedded code and external dependencies. A fresh document can use the ordinary active path again. The mode is heuristic and visibly labelled. It cannot run the JavaScript Google requests. The native browser remains incomplete for general websites, especially script-generated pages. The next compatibility gate needs genuine results, a selected destination and a successful return to the results. Test with multiple providers and fresh queries.

[Guest byte records](../os44ad/portable44ad.py) use the existing private workspace and extended executable area. The change moves history commit code into that area, preserves ordinary action limits, and permits longer links on passive pages. The redirect exception identifies the navigation record and checks the exact existing host after the www prefix. [Host tests](../os44ad/compat.log) cover omissions, malformed input, URL boundaries and return to active scripts. No compiler or assembler was used. Python handles byte placement, signing and external tests.

## Verification boundary

The [signed release](../os44ad/browser.pzapp) is 148,293 bytes. SHA-256 is `8c43ec5c6ad78bda1567a34394ca83eec3b6f8127a75feea0ab0a8e754c573a0`. The [decoder](../os44ad/packet.log) produced 159,705 bytes. Three public QEMU TCG sessions installed this package. Six private TLS tests used disposable signed variants with lab trust material. Each logged the emulated TPM, installation, live mappings and shutdown checks. The [verifier](../os44ad/evidence44ad.py) binds the recorded RGB hashes to 30 PNGs.

| Private test | Checked behavior |
|---|---|
| [Journal](../os44ad/journal.log) | Explicit click to a different host with a long URL and decoded query separator, no image fetch, active script on arrival |
| [Interactive](../os44ad/interactive.log) | DOM updates, keyboard entry, form submission and history branching |
| [Direct](../os44ad/direct.log) | Private TLS, decoded images, reflow, scrolling and unsupported dependency refusal |
| [Journey](../os44ad/journey.log) | Page redirects, reboot and conditional 304 |
| [Pair](../os44ad/pair.log) | Concurrent requests and 1,049,600-byte chunked transfer |
| [Reuse](../os44ad/reuse.log) | Fresh hits, dual validators and no-store refetch |

The offline [script comparison](../os44ad/interop.log) matched 224 selected results. The [Chromium matrix](../os44ad/oracle.log) matched 52/52 fragments and 324/324 crossed-tag cases. The [strict html5lib comparison](../os44ad/compare.log) exited 1 with 51/52 and 303/324 respectively. These compare the existing DOM parser on selected inputs. They give no percentage for website coverage or the passive scanner. This was a focused regression run. KVM endurance, physical hardware and production qualification remain separate.
