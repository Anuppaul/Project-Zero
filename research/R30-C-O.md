# R30-C-O — Native mixed Bengali punctuation, numbers and symbols

Bounded native shaping/Xorg lab subgate. IDs 169–176 add two read-only
font assets and six machine-code components; 82 genuine entries, all
prior 74 byte-identical. All 63 previously absent spacing P/N/S/Z
scalars supported by the pinned font now admitted as singleton rules;
442 base rules, 10,906 recipes, 536 used glyphs. Native initial forms
after admitted punctuation/digits; exact UTF-8 clusters with native
default wrapping and keyboard. No runtime font library.

Independent HarfBuzz exact glyph/position/cluster comparisons:
3,969 exhaustive symbol pairs, 3,276 mixed word contexts, 50 digit
prebase contexts, 2,000 mixed documents, 136 actual CLI cases.
14,402 exact prior unit cases, 473 exact prior masks, 200 raster
pixel oracles, 464 keyboard cases. 16,000 staged edit transactions,
35 exact prior executable rebuilds, 21 actual Xorg groups. Seven
previous contextual examples now admit; unsupported scripts still
refused. [ABI/evidence](../r30co/README.md) · [Results](../r30co/components.json)
· [Actual Xorg capture](../r30co/preview.png).

Full expanded SDK remains 1/14; next R30-C-P bounded Latin fallback,
script/run selection and mixed-script cluster qualification. Broader
shaping, bidi, IME, Wayland and production acceptance open.
