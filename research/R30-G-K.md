# R30-G through K · Linux x86-64 lab acceptance

[Reproduction and ABI](../r30gk/) · [Digests](../r30gk/SHA256SUMS) · [Ledger](SDK-EXPANSION.md)

All five bounded profiles passed on the R30-F base. Catalog size is 2,821,464 bytes. SHA-256 is `e65248a95b819b4f502dbc2a933c3988a71d4201bca203f7f005a4f9c0d5750d`. The independent audit preserved 130 existing records and verified 21 new executable entries and one read-only asset. All five consumer ELFs rebuilt identically.

| Gate | Evidence |
|---|---|
| G | 2,000 scheduler traces, all 65,537 Q16 weights, cancellation and reversal. One Xorg run observed 54 distinct positions over 0.902 s. Sampling and scheduling vary. |
| H | 49,152 pixels matched independent composition. 2,048 coverage and blur cases and 512 transformed samples passed. |
| I | All 1,112,064 Unicode scalar values, 5,006 varints, 1,500 overlapping or disjoint moves and searches, set ordering, malformed input and 12 application cases. |
| J | Directory traversal, atomic replacement, old-reader consistency, symlink checks and interrupted writing. SIGXFSZ after 17 bytes left the previous version intact. Explicit cleanup restored writes. No power-loss or competing writer certification. |
| K | Local DNS answer correlation, TCP, HTTP framing, TLS trust and hostname failures, truncation, WebSocket accept, masking, reverse binary response and close. OpenSSL 3 supplies TLS and handshake digest and encoding through explicit callbacks. The standalone network ELF exercises DNS. Other protocols run through native ABIs in the external harness. |

The evidence covers the declared profiles. Production and physical desktop acceptance remain separate.
