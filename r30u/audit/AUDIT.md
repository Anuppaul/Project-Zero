# Extended SDK audit · R30-U

[Component index](components.tsv) · [Application map](applications.tsv) · [Native selector results](catalog.json).

175 records: 160 executable, 15 read-only. All selected independently by the native SDK, aligned, permission-checked and inspected by Core; altered descriptor digest refused for every record. All 174 R30-T records preserved exactly; prior behavior evidence indexed [here](../../r30t/audit/AUDIT.md). The additional ID 294 has a separate HarfBuzz/coverage-derived [pixel oracle](../test_render.py). The new host application's native pane presentation is verified against projected/raster reference bytes on real private Xorg. Its new font and atlas blobs are in a distinct read-only non-executable ELF load segment. The earlier ID 288 payload retains its embedded immutable Unicode table. Host loader/import validation is separate from Core inspection of native static selections.

The 19 applications include all 18 unchanged predecessors. Actual desktop input daemons and XWayland acceptance are not accounted as passed.
