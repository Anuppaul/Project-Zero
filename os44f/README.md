# Zero Browser v6 · R44-F

[![Eight live results for saturn, first three visible](search.png)](search.png)

[Example Domain](example.png) · [Destination confirmation](confirm.png) · [NASA in the reader](nasa.png) · [Measurements](../research/R44-F.md) · [VM log](network.log)

## Try it in the managed lab

With the browser focused, press **F1**, **F2**, **Esc** to grant network access. Press **L** to edit the address, then **Enter** to navigate. Enter a bare DNS name such as `example.com`, a short HTTPS address or words such as `saturn`. Local library names still resolve locally. Use lowercase ASCII and up to 38 typed characters. The semicolon key enters a colon. A space in a word query becomes %20. Select a supported result, check the destination and explicitly click its address. **Left** can fetch the original results again, **R** reloads and **F** changes the layout. Toggle the grant again to revoke access.

The browser sends real search terms to Brave. The configured proxy can see the request and response. Use public test data only. The reader extracts text and draws native controls. It does not reproduce the original site's design.

## Reproduce

Start from the [Q35 guest prerequisites](../os44c/README.md#run-a-guest-session) including [storage](../os43h/README.md), fonts, OVMF, QEMU, swtpm, Python with cryptography and Pillow. Run from the repository root, with assertions enabled, using fresh output directories.

The environment must supply its managed loopback HTTP CONNECT service via HTTPS_PROXY and its matching public CA in the host trust store. [Provisioning](trust44f.py) requires the named lab issuer and embeds only public verification data and a port in the disposable resident image. It will fail on an unrelated host. No proxy, CA signing key, credentials or captured TLS sessions are distributed. Browsing depends on a reachable service and matching certificate profile. Never install a new root merely to make this test pass.

```sh
(cd os44f && sha256sum -c SHA256SUMS)
python3 -Bu os44f/sign44f.py
python3 -Bu os44f/evidence44f.py
python3 -Bu os44f/audit44f.py
python3 -Bu os44f/check44f.py
python3 -Bu os44f/verify44f.py network-captures
for mode in book images bad disk
do
  python3 -Bu os44f/regression44f.py "$mode" --capture "regression-$mode"
done
```

The first four commands work offline with the repository dependencies. The live check requires the real search provider to return compatible markup, the expected NASA result within the visible rows and the recorded phrases on the target sites. Content, ordering and availability can change. For other addresses, the optional QMP operator is `python3 -Bu os44f/open44f.py --capture manual example.com 'red planet'`. It reports the browser status for each input.

## Runtime boundary

- The [resident](native44f.py) checks app identity, generation and the revocable foreground grant, owns the NIC and supplies a bounded in-order TCP stream, UTC from the lab RTC and the provisioned verification record. QEMU user networking reaches the assigned loopback endpoint. Public DNS and upstream connections are handled by the managed proxy.
- [Browser code](web44f.py) sends CONNECT, performs [TLS 1.2](tls44f.py) and sends an encrypted GET only after authenticating the peer. [P-256](curve44f.py), [AES-128-GCM](record44f.py) and [certificate checks](cert44f.py) execute inside the guest. The signed payload contains direct x86-64 bytes with fixed-up offsets. Python provides external layout, disposable signing, provisioning, input and verification. No assembler, compiler, host page converter or browser engine is in the guest path.
- The [reader](reader44f.py) accepts successful HTTP/1.1 text/html with either Content-Length or a restricted chunked encoding. It checks authenticated closure and limits the plaintext including headers to 512 KiB. It presents up to eight compatible Brave results and projects up to 1,440 ASCII body characters from a page. It uses the existing local layout engine for the generated view. Provider-specific confirmation accepts short absolute HTTPS destinations up to 53 characters. The app retains temporary page data in private memory. It clears the working key buffers after each fetch.
- Local signed library, Files and image behavior use the [R44-E document profile](../os44e/README.md#implementation-scope). This version replaces that lab's plain HTTP transport and refuses cleartext URL entry.

## Scope

The guest authenticates a managed proxy certificate for the requested DNS name. The proxy terminates TLS and controls the separate connection to the origin. This validates the guest-to-proxy leg only. Direct public Web PKI, intermediate chain building, revocation, wildcard and multi-name SAN support, trusted time outside the lab, TLS 1.3, broader cipher support and independent cryptographic review remain open. The profile requires AES-NI and RDRAND. Do not use this research build for private data, credentials or production security decisions.

Unrestricted public networking, TCP loss recovery, asynchronous navigation, arbitrary link traversal, redirects, cookies, compressed bodies, remote subresources, full HTML/CSS, JavaScript, Unicode network text and arbitrary website compatibility remain open. The URL classifier treats dots, slashes and colons as address syntax. The native reader uses bounded markup patterns and may omit text or include navigation. This is a managed lab milestone.
