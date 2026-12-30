# Extended SDK audit · R30-V

[Component index](components.tsv) · [Application map](applications.tsv) · [Native selector results](catalog.json).

181 records (165 RX, 16 R) individually selected, permission/alignment checked and natively inspected; 181 corrupt descriptor digests refused. The complete 175-record predecessor is preserved byte-for-byte, with historical behavioral evidence in [R30-U](../../r30u/audit/AUDIT.md). IDs 295–300 add native word wrapping, edit geometry, viewport renderer and pinned-font bullet coverage; each has independent oracle tests. All 19 predecessor apps are preserved. The new 20th app has real Xorg presentation, clipboard, XKB and XIM evidence. It uses native text geometry, with no direct Pango calls; GTK still loads Pango transitively. The two open SDK gates are not certified by this work.
