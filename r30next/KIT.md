# Project Zero · Expanded SDK R30-N laboratory kit

Linux x86-64. This is a reproducible integration candidate. Keep the released SDK 1.1 installation separate. Extract in a fresh private directory and verify the archive digest against the repository before running the tools.

From the extracted kit root run `sha256sum -c SHA256SUMS`. The candidate selector is `bin/pz-sdk-expanded`, the existing inspector is `bin/pz-core`, and the 168-entry catalog is `catalogs/expanded.pzc`. The inventory in `abi/` identifies 154 executable and 14 read-only records. File permissions on individual example .bin files are data-only. Never launch raw .bin files as processes.

## Smoke test

```sh
printf 'English বাংলা' | examples/text-index | od -t x1
examples/paint > scene.rgbx
bin/pz-core inspect < examples/ime-card
```

The paint output is a 256 by 192 little-endian RGBX surface. The text index contains byte offset of LF or size, unique count, sum and sorted scalar varints. The ABI notes cover the database, worker pool, multimedia, Wayland transport and IME. Pipe the 2,068-byte output of ime-edit into ime-card to get a 384 by 128 BMP. Its top line shows committed text and its second line shows the pending composition. Each line accepts up to 256 bytes within the existing native label profile.

## Runtime boundaries

Each of the 13 consumer ELFs uses directly authored machine code. The Xorg examples need the dedicated X stream and cookie described in the repository. The Preferences example also needs a dedicated authenticated accessibility bus. Wayland needs a dedicated compositor connection. Only use pz-db and snapshot in separate private directories. The IPv4 client examples use local peers. The optional TLS and WebSocket SDK entries require a caller-provided OpenSSL 3 function table. No TLS provider is bundled. The Unicode and font notices appear in licenses/.

The release verifier, SDK request layout and full test harness are in [Project Zero](https://github.com/Anuppaul/Project-Zero/tree/main/r30next). No production, physical display, live audio device or universal text compatibility certification is implied.
