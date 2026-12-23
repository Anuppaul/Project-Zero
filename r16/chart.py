"""Build a static SVG using the actual uninstrumented CPU summary."""
import csv
from pathlib import Path

root=Path(__file__).resolve().parent
with (root/"run/summary.csv").open() as f:
    rows=list(csv.DictReader(f))
rows.sort(key=lambda r:(r["page"],r["revision"]))
width=900
m=max(1.1,max(float(r["max_cpu_pct"]) for r in rows)*1.05)
scale=600/m
x=182
height=377
colors={"r13":"#64748b","r14":"#3b82f6","r16":"#16a34a"}
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title des">',
     '<title id="title">R16 median whole-process CPU, 40 sleeping processes</title>',
     '<desc id="des">R13, R14 and R16 Apps and Processor medians, one logical CPU, three paired launches per build.</desc>',
     f'<rect width="{width}" height="{height}" fill="#fff" rx="12"/>',
     '<g font-family="system-ui,sans-serif" fill="#202936">',
     '<text x="24" y="29" font-weight="bold" font-size="19">Native UI invalidation · CPU comparison</text>',
     '<text x="24" y="48" font-size="12">Median CPU (% of one core) · 3 matched triplets · 40 sleeping fixtures</text>']
for i,r in enumerate(rows):
    y=67+42*i+(12 if i>=3 else 0)
    value=float(r["median_cpu_pct"])
    svg += [f'<text x="24" y="{y+17}" font-weight="600" font-size="14">{r["revision"].upper()} {r["page"]}</text>',
            f'<rect x="{x}" y="{y}" width="{max(0,value)*scale:.2f}" height="24" rx="3" fill="{colors[r["revision"]]}"/>',
            f'<text x="{x+value*scale+9:.2f}" y="{y+17}" font-size="13">{value:.3f}%</text>']
target=x+scale
svg += [f'<path d="M {target:.2f} 61 V 332" stroke="#b91c1c" stroke-width="1.5" stroke-dasharray="5 4"/>',
        f'<text x="{target:.2f}" y="353" text-anchor="middle" font-size="12" fill="#b91c1c">1% target</text>',
        '</g></svg>']
print("\n".join(svg))
