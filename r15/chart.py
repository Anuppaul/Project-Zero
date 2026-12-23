"""Generate an accessible static SVG from recorded scope means."""
import csv
from pathlib import Path
from xml.sax.saxutils import escape

root = Path(__file__).resolve().parent
rs = list(csv.DictReader((root/"run/summary.csv").open()))
rs.sort(key=lambda r:(r["page"],r["revision"]))
colors = ("#17803d","#6d798b")
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="328" viewBox="0 0 900 328" role="img" aria-labelledby="title desc">',
       '<title id="title">R15 — main-thread CPU per live interval</title>',
       '<desc id="desc">Stacked bars showing measured sampling tick and between-tick CPU in milliseconds across Apps and Processor views. Small Debian Xvfb test, three pairs.</desc>',
       '<rect width="900" height="328" rx="14" fill="#ffffff"/>',
       '<g font-family="system-ui,sans-serif" fill="#202936">',
       '<text x="24" y="32" font-size="19" font-weight="bold">R15 · Where does main-thread CPU time go?</text>',
       '<text x="24" y="53" font-size="12">CPU milliseconds / live interval · three paired runs · sparse-process Xvfb lab</text>']
scale = 118
for i,r in enumerate(rs):
    y = 82+i*48
    a = float(r["tick_inclusive_ms"])
    b = float(r["between_ticks_ms"])
    label = escape(r["revision"].upper()+" "+r["page"])
    svg.extend([f'<text x="24" y="{y+16}" font-size="14" font-weight="600">{label}</text>',
                f'<rect x="175" y="{y}" width="{a*scale:.2f}" height="24" rx="3" fill="{colors[0]}"/>',
                f'<rect x="{175+a*scale:.2f}" y="{y}" width="{b*scale:.2f}" height="24" rx="3" fill="{colors[1]}"/>',
                f'<text x="{181+(a+b)*scale:.2f}" y="{y+17}" font-size="13">{a+b:.3f} ms</text>'])
svg.extend(['<rect x="175" y="284" width="14" height="14" rx="3" fill="#17803d"/><text x="197" y="296" font-size="13">Sampling tick</text>',
            '<rect x="349" y="284" width="14" height="14" rx="3" fill="#6d798b"/><text x="371" y="296" font-size="13">Between-tick residual (not exclusive GTK)</text>',
            '</g></svg>'])
print("\n".join(svg))
