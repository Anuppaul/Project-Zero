# R44-A · Zero Browser on Zero OS

[Verification](../research/R44-A.md) · [Signed lab package](browser.pzapp) · [Machine code](browser44.py) · [Host results](host.log) · [Guest results](vm.log) · [History tests](edges.log) · [Checksums](SHA256SUMS)

Zero Browser opens a small collection of HTML documents bundled with its signed application. The launcher installs it on the R43-U desktop. The browser reads the original UTF-8 bytes, wraps words, resolves links, manages scrolling and records Back history in a separate Ring 3 task. Its only requested application permission is UI access. Internet browsing and opening arbitrary files on the desktop remain future work.

[![Zero Browser with local links](index.png)](index.png)

| Key | Action |
|---|---|
| N | Select the next link, bringing it into view |
| Enter | Open the selection or select the first link if none is active |
| Backspace | Restore the last document, scroll position and selected link |
| Up / Down | Scroll one line and clear the selection |
| Page Up / Page Down | Scroll six lines |
| Home / End | Jump to the first or last screen |
| Esc | Close the window and release the task |

[বাংলা](bangla.png) · [Following a link below the fold](reveal.png) · [Blocked external navigation](blocked.png)

## Reproduce

Start with a full checkout on Linux x86-64. Follow the [Q35 and Secure Boot setup](../os43h/README.md) and [R36 reference-renderer prerequisites](../os36/README.md). The VM uses QEMU TCG, OVMF Secure Boot, swtpm 2.0, 256 MiB RAM and disposable backing files. The host uses Python with assertions enabled, cryptography, Pillow and the independent R36 font oracle. Run these commands from the repository root. Each VM invocation creates fresh state and removes it on exit.

```sh
set -eu
(cd os43u && sha256sum -c SHA256SUMS)
(cd os44a && sha256sum -c SHA256SUMS)
python3 -B os44a/package44.py
python3 -B os44a/check44.py
python3 -Bu os44a/vm44.py --capture browser-screens
python3 -Bu os44a/session44.py --check
```

The package verifier reconstructs the unsigned segments, checks the published lab signatures and compares the entire package. The VM test submits a damaged copy first, installs the valid copy, navigates by keyboard, exits, empties the distribution medium and boots again. It checks the installed catalog, vTPM digest, executable mappings and screen. The second VM uses a different book to check failures and history eviction.

## Try your own book

Copy [pages](pages) to a new directory or use the bundled example directly. Put the starting document in `index.html`. Link to other files with exact names, for example `<a href="bangla.html">বাংলা</a>`. Choose a new capture directory on each run.

```sh
python3 -Bu os44a/session44.py --pages os44a/pages --capture my-visit n n ret
```

This [tested sequence](example.log) produces a PNG after launch and after each key. The last image is `my-visit/003_ret.png`. Additional key names are `backspace`, `up`, `down`, `home`, `end`, `pgup` and `pgdn`. The runner sends keyboard events to QEMU. It signs the directory with a fresh test identity for that deployment. The checked-in public fixtures are for the stock book only. Never treat these test roots as production trust anchors.

## Document profile

- One to eight nonempty files, at most 3,776 bytes total. Use 1–18 ASCII letters, digits, underscores or hyphens before `.html`. Links match case-sensitive filenames in the signed directory. No URL decoding, path traversal, network requests or external protocol handlers.
- Printable ASCII and UTF-8 U+0980–U+09FF. The SDK determines glyph coverage. The sample book exercises English, Bengali and mixed lines. The profile does not cover all Unicode text or every Bengali cluster.
- Exact tag forms in [the parser](browser44.py) include headings, paragraphs, divisions, line breaks, list items and double-quoted anchors. Tags are ASCII case-insensitive. Links occupy their own lines. Simple inline wrappers preserve text without styling. Six named character references are supported. This is a small reader grammar with no general HTML error recovery, CSS, JavaScript or DOM API.
- Up to 48 rendered rows per page, six visible at once. Each row has a 20-code-point limit and a conservative 342-pixel advance budget. ASCII uses pinned font advances and each Bengali code point reserves 32 pixels. Long ASCII runs split. An indivisible word that exceeds the Bengali budget or an oversized result produces a page error. The browser retains the previous document when following a link fails.
- Back history keeps 16 entries for this launch. There is no persistent browsing history. Closing the application frees the window, capability and task frames.
