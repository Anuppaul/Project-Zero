# Zero Browser v4 · Local CSS and images

[![Delta Atlas in the compact guest browser](compact.png)](compact.png)

[Journal](journal.png) · [বাংলা](bengali.png) · [Menu](menu.png) · [End of article](end.png) · [Transparent PNG and BMP](pixels.png) · [After reflow](narrow.png) · [Rejected image](refused.png)

Zero Browser v4 lays out local HTML in the browser task. A separate compositor draws the result. The [Delta Atlas article](pages/delta.html) contains CSS, English and Bengali text and a 360 × 220 PNG in a data URL. Its whole image is in the input file. The decoder also accepts other documents and images that fit the profile below.

## Try it

Use a full checkout on Linux x86-64 and the [R44-C prerequisites](../os44c/README.md#run-a-guest-session) including the [Q35 lab](../os43h/README.md) and [font reference setup](../os36/README.md). Run from the repository root with assertions enabled. Choose a fresh directory for each capture.

```sh
python3 -Bu os44d/open44d.py --html os44d/pages/delta.html --capture owner f f end home 2 3 1
```

The launcher boots a disposable Zero OS guest, tests a damaged signature, installs v4, opens three tabs and imports the HTML through the guest filesystem. The first screenshot shows the packaged journal. Open `owner/opened.png` for the disk article. The remaining frames show compact mode, restoration, scrolling, and tab changes. Each capture comes from QMP. The runner removes temporary virtual disks at exit.

Use the [existing controls](../os44c/README.md#using-the-browser) to navigate. F switches between the two supported geometries and recomputes the layout. The scrollbar counts 30-pixel bands on styled pages. The address bar still resolves only the three packaged names. Select a local HTML file in Files and grant read access with O. Its name should occupy 6–63 bytes including the extension. Revocation is available through F9 and X.

## Document profile

| Area | Implemented behavior |
|---|---|
| Selectors | Type, single class, ID, universal and comma lists. Matching uses folded ASCII name IDs. Use embedded style blocks before the content and quoted attributes. |
| Cascade | Per-property importance, inline style, specificity and declaration order. Text color, alignment, weight, size and line height inherit. Background color is propagated for text rasterization. |
| Text | Native English and Bengali shaping, word wrapping, headings, alignment, synthetic bold and local link underlines. Font sizes are bounded to 11–32 logical pixels. |
| Boxes | Nested block flow, single-value padding and margins, top and bottom margins, pixel or percentage widths, minimum heights, solid borders, corner rounding, hidden boxes and scrolling. Sizes include padding and borders. |
| Columns | Grid with two positive single-digit fr tracks and pixel gap. Flex supports the same two-column placement. The default split is equal. The following row advances below the taller column. |
| Images | Embedded base64 PNG or BMP. Pixel width follows the box and height follows aspect ratio unless specified. Clipped nearest-neighbour display, rounded corners and straight alpha blending. |
| PNG | 8-bit non-interlaced grayscale, grayscale with alpha, indexed color with optional palette alpha, RGB and RGBA. Stored, fixed and dynamic DEFLATE, all five row filters, chunk CRC and zlib Adler checks. |
| BMP | 40-byte information header, uncompressed 24-bit BGR and 32-bit BGRX, padded rows in either orientation. |

Supported declaration names are `color`, `background`, `background-color`, `width`, `height`, `padding`, `margin`, `margin-top`, `margin-bottom`, `font-size`, `line-height`, `font-weight`, `text-align`, `text-decoration`, `display`, `gap`, `grid-gap`, `grid-template-columns`, `border-width`, `border-color` and `border-radius`. Use three- or six-digit hex colors, positive integer pixel lengths or zero. Width also accepts integer percentages up to 100. See the [journal](pages/river.html) and [Bengali edition](pages/bangla.html).

## Reproduce

```sh
set -eu
for d in os43u os44a os44b os44c os44d; do (cd "$d" && sha256sum -c SHA256SUMS); done
python3 -B os44c/audit44c.py
python3 -B os44d/sign44d.py
python3 -B os44d/audit44d.py
for mode in book images bad disk; do
  python3 -Bu os44d/verify44d.py "$mode" --capture "$mode"
done
python3 -Bu os44d/large44d.py
```

Use this resident profile with the published [browser package](browser.pzapp). The guest instructions are literal x86-64 bytes with direct placement and relocations. Python provides external layout, test fixtures, lab signatures, VM driving and verification. No compiler or assembler is needed.

## Limits

The importer accepts up to 1 MiB. Plain documents still use the incremental reader. Styled documents buffer the file before layout, with 27 nested boxes, 128 selector records, 512 paint commands and a shared limit of 163,840 decoded pixels per active document. A wrapped line holds up to 76 UTF-8 bytes. The first styled markup should occur in the first packet. An unsupported plain token can also cause a rewind to the styled reader.

Full HTML and CSS compatibility remains open. In particular there is no general inline formatting model, selector combinators, media queries, external stylesheets, arbitrary CSS units, full Grid or Flexbox algorithm, JPEG, WebP, progressive image loading, sibling resource resolution, script execution or web navigation. The layout engine uses bounded name IDs and simplified parsing. This lab profile is intended for controlled inputs. Physical hardware, KVM, long endurance and production qualification remain separate.

[Design and measured results](../research/R44-D.md) · [Release checksums](SHA256SUMS)
