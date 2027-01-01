# Zero Browser · R44-C

Open an illustrated English and Bengali journal, switch between three tabs and read an HTML file selected in Zero OS Files. The browser runs in its own Ring 3 task. It currently reads local documents only.

[![Zero Browser with the river journal and Bengali tabs in the running guest](browser.png)](browser.png)

[বাংলা](bengali.png) · [Address entry](address.png) · [Menu](menu.png) · [Row selection](selection.png) · [Compact window](compact.png) · [From disk](file.png) · [Last page](end.png)

## Using the browser

| Task | Mouse | Keyboard |
|---|---|---|
| Open a tab | Click + or choose New tab from the menu | T |
| Switch or close a tab | Click the tab or its × | 1, 2, 3 or W |
| Follow a local link | Click the link row | N then Enter |
| Go back or forward | Click the arrows | Left or Right |
| Reload or visit the journal | Click reload or home | R or H |
| Open the reading list | Choose the list in the menu | G |
| Enter a local address | Click the address field, type and click the arrow | L, type, Enter |
| Scroll | Use the wheel or click the scroll track | Up, Down, Page Up, Page Down, Home, End |
| Open Files | Click the folder | O |
| Show the menu | Click the three lines | M, then Esc to dismiss |
| Switch between two window sizes | Click the square | F |

Each tab keeps its own signed page, scroll position, link focus and up to 16 Back steps. Opening another page after going back drops the old forward branch. Closing the last tab exits. Minimize opens Tasks. Press Enter there to return. Click a line of text to highlight it.

The address field accepts a replacement name. Try `river`, `bangla` or `guide`. The corresponding names with `.html` or the full local address such as `zero://river.html` also work. Backspace edits and Esc cancels. The field cannot grant file or network access.

To read from a mounted volume, open Files, press V to mount if needed, select an HTML file and press O. The browser receives a revocable read grant for that file. Back returns to the signed book. Switching away from the file ends access. Use F9 then X in Files to revoke explicitly. A disk document cannot open another file through a link.

## Run a guest session

Use a full checkout on Linux x86-64. Follow the [Q35 Secure Boot setup](../os43h/README.md) and [font reference setup](../os36/README.md). Use Python 3.11 or newer with assertions enabled, cryptography, Pillow and the R36 reference dependencies. Run from the repository root and choose a fresh capture directory each time.

```sh
python3 -Bu os44c/open44c.py --html os44c/pages/river.html --capture owner end home 2 3 1
```

The runner boots temporary media, installs the signed package and opens three tabs using guest input. It saves the first QMP capture as `owner/Zero-Browser-R44-C.png`, imports the selected document through the guest storage path, then records its first view and each requested action. The initial three-tab picture shows the signed book. The disk view is `owner/opened.png`. Omit the HTML option to use the packaged book alone. The runner discards the VM and disks after verification.

For your own document use a simple ASCII filename of 6–63 bytes including the HTML extension. The lab importer accepts 1 byte through 1 MiB. Start with the [document subset](../os44a/README.md#document-profile) and the [example pages](pages). This profile adds the exact tag `<img src="river.pzi">` for one built-in illustration. It reserves four layout rows and performs no resource lookup. Text wraps at a conservative advance budget or 44 scalars, whichever comes first. The signed book uses up to 48 rows per page. The disk reader rolls 48 rows through an 11-row viewport.

## Reproduce the checks

```sh
set -eu
for p in os43u os44a os44b os44c; do (cd "$p" && sha256sum -c SHA256SUMS); done
python3 -B os44b/check44b.py
python3 -B os44c/sign44c.py
python3 -B os44c/audit44c.py
python3 -Bu os44c/verify44c.py book --capture book
python3 -Bu os44c/verify44c.py mouse --capture mouse
python3 -Bu os44c/verify44c.py disk --capture disk
python3 -Bu os44c/transitions44c.py
python3 -Bu os44c/large44c.py
```

The [R44-C profile](core44c.py) includes changes to the resident, input and compositor. Use it with [version 3](browser.pzapp). Installing only the app on R44-B does not supply the display protocol. Guest code uses direct x86-64 byte records and relocations. Host tools handle layout, test signatures, input, capture and verification.

## Current limits

This is a local reader with a browser interface. Network navigation, CSS, JavaScript, general image decoding, search, downloads, persistent history, free resizing and drag selection with clipboard copy remain open. The guest uses a 640 × 480 logical desktop at 2× scanout. Character coverage follows the native English and Bengali subset. A backward seek outside the rolling window may reparse from the start. PZFS checks the full file for each new 32 KiB window.

[Measurements, isolation checks and test conditions](../research/R44-C.md) · [Previous reader](../os44b/README.md)
