# Extended SDK audit · R30-T

[Complete component index](components.tsv) · [Application map](applications.tsv) · [Native selector replay](catalog.json).

The 174 records contain 159 executable and 15 read-only records. Every record passed native selection, alignment and permission checks, Core ELF inspection and refusal of a corrupt selection digest. The catalog preserves all 173 R30-S records byte-for-byte. Historical behavior coverage remains indexed in [R30-S](../../r30s/audit/coverage.tsv). The new record 293 has independent HarfBuzz-backed output and refusal checks in [test_display.py](../test_display.py), and a test of the actual static edit/display stream in [test_stream.py](../test_stream.py). These behavioral tests are distinct from selector acceptance.

The new kit preserves all 17 earlier applications and adds the static ime-display. A bounded native composition projection does not establish actual XWayland, live external input daemons or native glyph presentation in the GTK window.
