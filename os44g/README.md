# Zero Browser v7 · R44-G

[![Full Delta Atlas document served by the private HTTPS test origin](atlas.png)](atlas.png)

[Compact view](compact.png) · [Wikipedia reader](wiki.png) · [Brave search](search.png) · [Test results and boundaries](../research/R44-G.md)

## What runs in the guest

The signed app negotiates TLS 1.3, validates the configured peer, submits one HTTP GET and checks the response through authenticated closure. The resident retains the R39 and R44-F authority checks and owns the NIC, one in-order TCP connection, endpoint configuration and RTC. Both modes require the foreground grant. Press **F1**, **F2**, **Esc** in the running browser. Press **L**, type the location and press **Enter**. Press **F** to change viewport. The inherited input limit is 38 lowercase ASCII characters. The semicolon key enters a colon.

| Connection | Trust boundary |
|---|---|
| Managed | The guest authenticates the configured lab proxy for the requested DNS name. The proxy terminates TLS, resolves the public host and handles the upstream connection. Searches go to Brave. |
| Direct | One assigned IPv4 endpoint, SNI and an exact DNS SAN. The guest uses its own public root record and constrained intermediate profiles. No CONNECT or automatic fallback to managed trust. The end-to-end success test used an isolated private hierarchy. |

The [transport](tls44g.py) implements TLS_AES_128_GCM_SHA256 with P-256 ECDHE, handshake and application HKDF secrets, transcript hashes, CertificateVerify, Finished, per-direction sequence numbers, [GCM records](record44g.py) and close_notify. It supports a narrowly defined ServerHello and empty EncryptedExtensions. It ignores structurally framed tickets and never resumes. It has no early data, TLS downgrade, arbitrary extension support, key updates or client certificates.

The [direct verifier](authority44g.py) checks ISRG Root X1 against RSA-4096/SHA-256 signatures on two pinned DER intermediates, Let's Encrypt R12 and R13. It checks time and issuer binding, SHA-256/RSA leaf signature, a 2048-bit RSA key with exponent 65537, critical basic constraints, digital signature usage, serverAuth, exact DNS SAN and RSA-PSS/SHA-256 CertificateVerify. Unknown critical leaf extensions fail closed. The signed [policy](anchors.json) fixes permitted DER fingerprints, offsets and validity. The two issuer certificates expire **12 March 2027 UTC**. An issuer rotation requires updated policy, fresh verification and a newly signed package.

This is a lab browser. General Web PKI, chain discovery, wildcard SANs, revocation, trustworthy time outside the VM, independent cryptographic review and a successful direct public-site test remain open. Use only public test data. The implementation is unsuitable for private credentials.

## Storage and rendering

[Incremental framing](stream44g.py) handles restricted Content-Length and chunked HTTP/1.1 in arbitrary record fragments. It counts the wire and decoded body separately. A 32 KiB header bound and a 1,769,408-byte retained prefix including headers protect the signed app's fixed working arena. The old 512 KiB rejection is gone. Excess bytes are authenticated and counted, then discarded. Missing final bytes, bad tags and unsupported encodings prevent successful presentation. The UI does not yet expose the retained-prefix indicator.

For supported HTML starting with a style block, body, or HTML and style prologue, the guest passes the original network document to the [existing layout engine](../os44e/document44e.py). This path accepts at most 1 MiB of markup and the existing CSS, text and embedded-image subset. Unsupported documents can fail layout. The [reader](reader44g.py) handles other pages via bounded patterns, including a title and up to 1,440 ASCII text characters. Search and destination confirmation have distinct views. Reader mode does not preserve full site layout. Remote subresources, external stylesheets, JavaScript, general redirects, cookies, compression, arbitrary navigation and full HTML/CSS support remain open.

## Reproduce

Use the [Q35 prerequisites](../os44c/README.md#run-a-guest-session), [storage environment](../os43h/README.md), fonts, OVMF, QEMU, swtpm and Python with cryptography and Pillow. Use fresh capture paths and enable assertions. All guest logic is hand-placed x86-64 bytes. Python performs external byte layout, provisioning, test serving, signing, QMP control and checks. No compiler or assembler is required.

From the repository root, verify the package and recorded evidence offline.

```sh
(cd os44g && sha256sum -c SHA256SUMS)
python3 -Bu os44g/sign44g.py
python3 -Bu os44g/evidence44g.py
python3 -Bu os44g/audit44g.py
```

Supply the original public DER files from the CA's [R12](https://letsencrypt.org/certs/2024/r12.der) and [R13](https://letsencrypt.org/certs/2024/r13.der) entries, and the independently installed ISRG Root X1 PEM. The offline policy check verifies the pinned root fingerprint. The direct VM tests create disposable packages. The two private origin tests generate transient issuer keys and use local TLS servers. Neither changes the release policy or installs trust on the host.

```sh
python3 -Bu os44g/anchors44g.py /usr/share/ca-certificates/mozilla/ISRG_Root_X1.crt r12.der r13.der
python3 -Bu os44g/issuer_vm44g.py r12.der r13.der
python3 -Bu os44g/direct44g.py atlas-run
python3 -Bu os44g/large44g.py large-run
```

The live test requires the [managed lab issuer and HTTPS_PROXY](../os44f/trust44f.py). Ordering, markup and network availability may change. The final certificate check in check44g also requires that environment. The operator can supply a single authorized public A record with the optional --origin-ip flag in an independent environment with direct connectivity. The URL must contain the matching DNS hostname. Only the direct profile is selected for that guest. No arbitrary public origin was qualified here.

```sh
python3 -Bu os44g/check44g.py r12.der r13.der
python3 -Bu os44g/verify44g.py public-run
python3 -Bu os44g/open44g.py --capture manual example.com saturn
for mode in book images bad disk
do
  python3 -Bu os44g/regression44g.py "$mode" --capture "regression-$mode"
done
```
