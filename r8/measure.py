"""Replay saved artifacts. This measures host preparation, not generation."""
import csv,hashlib,os,platform,shlex,statistics,subprocess,tempfile,time
from pathlib import Path
import tiktoken
import lab
os.chdir(lab.ROOT)
def read(path):return Path(path).read_bytes()
def cmd(args,**kw):return subprocess.run(args,check=True,**kw)
enc=tiktoken.get_encoding('o200k_base')
def count(b):return len(enc.encode_ordinary(b.decode()))
flags=shlex.split(os.environ['CFLAGS']+' '+os.environ['LIBS']) if os.getenv('LIBS') else shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','gtk+-3.0'],text=True))
rows=[]
with tempfile.TemporaryDirectory() as folder:
    output=Path(folder)/'app'
    spec=lab.read('todo.json')
    raw=read('todo')
    ui=[read(x) for x in ('board.ui','row.ui','style.css')]
    core=read('board.core')
    packed=read('todo.pz8')
    source=read('reference.c')
    methods=['C','hex','overlay']
    print(platform.platform(),subprocess.check_output(['gcc','-dumpfullversion'],text=True).strip(),tiktoken.__version__)
    print('C tokens alone',count(source),'assets',sum(map(count,ui)),'total',count(source)+sum(map(count,ui)))
    print('flat hex tokens',count(read('todo.hex')),'object JSON tokens',count(read('todo.json')))
    print('core plus exporter hex tokens',sum(count(subprocess.check_output(['basenc','--base16','-w64',x])) for x in ('board.core','zero-export')))
    print('C asset bytes',sum(map(len,ui)))
    for i in range(31):
        for method in methods[i%3:]+methods[:i%3]:
            output.unlink(missing_ok=True)
            start=time.perf_counter_ns()
            if method=='C':
                cmd(['gcc','-Os','-s','reference.c','-o',str(output),*flags])
            elif method=='hex':
                with output.open('wb') as out:cmd(['basenc','--base16','-d','todo.hex'],stdout=out)
            else:
                with output.open('wb') as out:cmd(['./zero-export'],input=read('board.core')+read('todo.pz8'),stdout=out)
            output.chmod(0o700)
            dt=(time.perf_counter_ns()-start)/1e6
            data=output.read_bytes()
            if method=='C':
                if not i:expected=data
                assert expected==data
            else:assert data==raw
            if i:rows.append((i,method,dt,len(data),lab.sha(data)))
    print('C byte-identical to GUI reference',Path('reference').exists() and expected==read('reference'))
    for method in methods:
        sample=sorted(t for i,m,t,n,h in rows if m==method)
        print(method,'median ms',round(statistics.median(sample),4),'p95 ms',round(sample[28],4))
    with open('timings.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['round','method','wall_ms','elf_bytes','sha256'])
        w.writerows(rows)
