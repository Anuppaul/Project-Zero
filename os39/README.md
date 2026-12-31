# R39 · Native secure networking

[Target architecture](../os31/TARGET-ARCHITECTURE.md) · [VM results](../research/R39.md) · [Component offsets](components.json) · [Checksums](SHA256SUMS)

![Notes reports Denied while Goals reports Received after a Bengali text exchange in QEMU](connected.png)

The desktop can exchange application data with an authenticated UDP peer. The guest owns the Ethernet device, resolves the peer name, selects the next hop, constructs and checks packets, negotiates DTLS and manages connection loss. All guest execution is direct x86-64 machine code. Python places literal bytes, creates disposable test media and runs external checks. The other end of the connection uses the host's OpenSSL library.

## Try the desktop

Use the [R38 VM prerequisites](../os38/README.md) plus a Linux host with OpenSSL 3 libssl.so.3, PSK-AES128-CCM, QEMU user networking and filter-dump. The guest CPU needs NX, AES-NI and RDRAND for secure service. The comparison test also uses AES-NI on the host. Run with Python assertions enabled. Use only disposable media and an emulated TPM.

```sh
(cd os39 && sha256sum -c SHA256SUMS)
python os39/media39.py prepare "$HOME/pz-r39-vm"
python os39/media39.py check "$HOME/pz-r39-vm"
python os39/media39.py run "$HOME/pz-r39-vm"
```

Prepare requires a new directory. Check compares the headless launcher with the saved pixels. Run requires a local QEMU display backend. A new local peer, random 128-bit shared key and two loopback UDP ports are provisioned on each launch. The lab helper removes the temporary ESP on orderly exit. Treat that image as private, including any copy left after a host crash. Keep the work disk, firmware variables, dedicated NVMe fixture and software TPM together. Use only one instance per directory. QEMU user networking is enabled. The guest profile selects the host alias 10.0.2.2 for both lab services.

1. Open Notes and press F6. The app reports **Denied**. Notes lacks signed network eligibility.
2. Press F1, select Goals with Down and press Enter. F6 still reports **Denied** until a grant exists.
3. With Goals focused, press F1, F2, then Escape. F2 in the launcher toggles network permission for the foreground window. The shell reports the decision.
4. Press F6 in Goals to send the current text. **Received** indicates that the authenticated echo matched. Edit the text and press F6 again to reuse the session.
5. F3 inside the client switches keyboard layers. With the alternate layer active, F6 sends one request that permits a distinct reply. A lost reply leaves the outcome unknown. Check the peer before repeating a consequential operation.
6. In the launcher, F3 resets the NIC and drops session keys. F2 revokes a live grant. Closing a client also retires its grant. A replacement in the same slot needs a new grant.

Use synthetic text. This lab has one active grant, one pinned peer and one outstanding request. The launcher delegates the grant to the focused window, independently of the highlighted launcher row. Focus changes alone do not revoke it. Granting another eligible owner retires the old owner.

## Native interface

The [resident](net39.py) extends the authenticated R37 dispatch. The package verifier accepts a new signed eligibility bit 0x10. Both the GUI bit 0x08 and network eligibility are required. The manager retains its existing restricted authority. Its operation 0x3e takes selector 7 for the grant toggle or 8 for NIC reset in the private page at offset 0xd8. Applications cannot issue these management commands.

The client enters INT 80h with RAX 0x3f, RBX as below, RCX equal to the current slot and RDX equal to its generation. The service authenticates the executing context, signed loader receipt, live capability and window generation. It accepts data only at the fixed private page address 0x8000001000. The record starts at offset 0xc00 with a little-endian 32-bit length and 1–512 bytes of payload. The editor supplies up to 84 UTF-8 bytes.

| RBX | Effect |
| --- | --- |
| 0x3900 | Submit an idempotent echo. An exact authenticated reply is required. A reconnect may resend the immutable request. |
| 0x3901 | Take the private response once. RAX gives the byte count. |
| 0x3902 | Cancel and release the grant. |
| 0x3903 | Submit an arbitrary request. Accept an authenticated response of 1–512 bytes. Never automatically resend after the application datagram has been submitted. |

The result is zero for successful submission, −11 for busy or no result, −13 for denied, −19 for unavailable management operations, −22 for invalid arguments or −110 for exhausted retries or an uncertain reply. The service retains no caller pointer. A supervisor-owned copy decouples outstanding requests from ongoing edits.

## Wire profile and boundaries

- [Network service](wire39.py) runs on the BSP after application processors join. It handles one receive per poll and uses the R31-I PCI NE2000 driver. The anonymous R31-I echo handler is omitted. A 24-byte trusted record holds IPv4 address, mask, gateway, DNS server, allowed peer address and two ports in network order. Direct and gateway routes use separate ARP resolution. The single-question resolver accepts an exact compressed A answer for peer.test and pins the returned address.
- [DTLS client](dtls39.py) uses a full DTLS 1.2 handshake with the PSK identity zero, extended master secret and TLS_PSK_WITH_AES_128_CCM. The bounded server profile uses a 32-byte session ID, the tested OpenSSL extension order, no identity hint, cookie exchange, resumption or handshake fragmentation. It accepts the tested coalesced and separate handshake records. Datagram loss triggers a fresh session with a fresh ClientHello.
- [Record protection](secure39.py) uses the existing SHA-256 routine, a native TLS PRF and AES-NI with 16-byte CCM tags. Record sequence and epoch are authenticated. A strict receive high-water mark discards duplicates and out-of-order application messages. The guest publishes plaintext only after tag verification. No plaintext fallback exists.
- A flight has 180 guest ticks to complete. Retry delays are 50, 100 and 200 ticks. A request can make four attempts. Idle sessions expire after 6,000 ticks. The nominal timer frequency is 100 Hz. The controller is re-admitted on retry. Session keys and queued payloads are cleared on grant retirement.
- The test key is readable to the trusted host and is present in its ephemeral EFI image. This PSK profile provides no forward secrecy. Deployment needs protected provisioning, rotation and security review. Public artifacts include a [masked service slice](network.bin) with zeroed profile and key slots. Its relative references require the resident image. [Public signing fixtures](public.json) contain only moduli and signatures.

## Reproduce the checks

```sh
python os39/vectors39.py
python os39/repro39.py
for n in 1 2 4 8
do
    python os39/check39.py "$n" || exit 1
done
python os39/route39.py 2
python os38/check38.py 4
```

The first two commands compare crypto outputs and reconstruct the public components and recorded hashes. The next commands perform fresh VM boots. The desktop uses QEMU user networking and independent packet captures. The route test uses an isolated Ethernet socket and forwards intact DTLS datagrams to a real UDP OpenSSL server. The external tools supply keyboard events and link changes through QMP. They observe memory, disks and frames without writing guest state. For the exact test scope and outstanding limitations see the [research record](../research/R39.md).
