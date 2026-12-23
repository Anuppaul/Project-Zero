"""Render paired observations without hiding individual runs."""
import csv,sys
from pathlib import Path
rows=list(csv.DictReader((Path(sys.argv[1])/'paired.csv').open()))
print('''<svg xmlns="http://www.w3.org/2000/svg" width="800" height="322" viewBox="0 0 800 322" role="img" aria-labelledby="title desc">
<title id="title">Resources search CPU by matched run</title>
<desc id="desc">Each pair compares R16 with R18 while typing six queries with 256 idle workers. One logical CPU equals 100 percent.</desc>
<rect width="800" height="322" rx="16" fill="#101b2c"/>
<g font-family="sans-serif" fill="#f4f8ff">
<text x="28" y="37" font-size="21" font-weight="bold">Search CPU per matched pair</text>
<text x="28" y="61" font-size="14" fill="#bfcee2">256 idle workers · six queries · one logical CPU = 100%</text>
<text x="595" y="36" fill="#ffb768">● R16</text><text x="685" y="36" fill="#66e1cd">● R18</text>''')
for i in range(4):
    y=94+i*54
    print(f'<text x="28" y="{y+13}" font-size="15">Pair {i+1}</text>')
    for j,(rev,color) in enumerate([('r16','#ffb768'),('r18','#66e1cd')]):
        value,=[float(r['cpu_pct']) for r in rows if r['phase']=='typing' and r['build']==rev and int(r['pair'])==i]
        width=value*51
        h=y+20*j
        print(f'<rect x="105" y="{h-11}" width="{width:.2f}" height="13" rx="3" fill="{color}"/><text x="{115+width:.2f}" y="{h}" font-size="14">{value:.2f}%</text>')
print('<path d="M156 78V286" stroke="#fff" stroke-dasharray="3 4"/><text x="130" y="306" font-size="13">1% target</text></g></svg>')
