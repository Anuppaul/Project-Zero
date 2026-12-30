# Expanded SDK audit · R30-W

184 native reusable records, 168 RX and 16 R. Every selected record independently inspected, alignment/permission checked, and corrupt digest refused. All 181 R30-V records are byte-identical. Three additive records implement the 2 KiB default Unicode break map and integrate it with native line layout and viewport.

The active distribution contains 18 applications and 2 native SDK tools. 17 predecessor applications and both tools are preserved byte-for-byte. The three historical GTK editor applications are intentionally omitted from the active kit; the R30-V kit remains available unchanged. The new Xlib editor's verified ELF dependency closure has no GTK/Pango/Cairo; both tools and all other active apps have no dynamic segment/interpreter. The independent test uses GTK only as an external peer/oracle, not a delivered runtime.

[Component index](components.tsv) · [Application index](applications.tsv) · [Selector replay](catalog.json) · [Owner-revised bounded acceptance scope](../GATES.md).
