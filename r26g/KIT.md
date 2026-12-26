# Project Zero native SDK kit 1.1.0-lab.1 — Linux x86-64

This is a bounded developer kit, not the DBES production release or an OS.
The bundled Core and selector are byte-identical to R25-G and R26-A. Catalog
IDs 1–5 and 100–114 retain their exact ABI v1 bytes; the separate historical
add64 fixture (ID 77) remains separately pinned.

## Build and inspect

Use an already authenticated independent catalog pin from the trusted
repository release record, not an untrusted request. After external archive
verification and extraction into a new trusted working directory:
```sh
PIN=361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105
bin/pz-sdk "$PIN" < requests/text-fingerprint.pzs > /tmp/text-fingerprint
cmp /tmp/text-fingerprint examples/text-fingerprint
bin/pz-core inspect < /tmp/text-fingerprint > /tmp/pz-inspection
chmod 700 /tmp/text-fingerprint
printf 'hello' | /tmp/text-fingerprint | od -An -tx1
```
Use a fresh output path; authorize execution separately after reviewing
machine bytes. For legacy examples use the exact pins and request names in
manifest.json. The canonical catalog can rebuild older compatible selections
by replacing only the catalog section and length in PZSDK01; the separate
add64 extension is not part of the canonical 20-entry catalog.

The actual native runtime includes no compiler, assembler, Python, shell
or shared application library. Native ELF files need Linux x86-64 4 KiB
pages and documented syscalls; store tools require SSE4.2 and dedicated
private directories. Signal Panel needs trusted authorized X11 transport
and an X server (host, not bundled). Local NoteMirror is a local exchange
and persistent store integration, not remote network identity or physical
durability acceptance. Read ABI documents before supplying records or paths.

Included: native Core/selector, catalog snapshots, explicit component
inventory, reviewed independent examples and requests, selected R23-A static
local storage/exchange tools and exact images, license/notice and upstream
ABI documentation. R23-A authenticated lifecycle executables, ambient host
libraries, hosted AI adapters, production credentials and R28/R29 release
authority are outside this kit. The R23-A ABI document describes more than
the subset included here; don't infer additional commands from that document.
No signing, automatic admission, arbitrary-code safety, production readiness,
physical Ubuntu or OS claim. Host-side archive validation/provisioning is
external tooling only.
