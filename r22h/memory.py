"""Live memory snapshot after exchange, before output sink is drained."""
import pathlib,subprocess as sp,tempfile,csv,statistics,sys,os
from test import pack,expected
R=pathlib.Path(__file__).resolve().parent
def run(out):
    data=bytes(range(256))*4096;want=expected(data);rows=[]
    for mode in ('a','b','f'):
        for g in range(5):
            with tempfile.TemporaryFile() as src:
                src.write(pack(data));src.seek(0)
                p=sp.Popen([R/'exchange',mode],stdin=src,stdout=sp.PIPE)
                try:
                    prefix=p.stdout.read(16);assert prefix==want[:16] and p.poll() is None
                    proc=pathlib.Path(f'/proc/{p.pid}')
                    vals={l.split(':')[0]:int(l.split()[1]) for l in (proc/'smaps_rollup').read_text().splitlines() if l.startswith(('Rss:','Pss:'))}
                    libraries=set();anon_rx=0;anon_rwx=0
                    for line in (proc/'maps').read_text().splitlines():
                        c=line.split(maxsplit=5);a,b=(int(x,16) for x in c[0].split('-'))
                        if len(c)==5 and c[1]=='r-xp':anon_rx+=b-a
                        if len(c)==5 and 'w' in c[1] and 'x' in c[1]:anon_rwx+=b-a
                        if len(c)==6 and c[5].startswith('/') and ('.so' in pathlib.Path(c[5]).name or 'ld-linux' in c[5]):libraries.add(c[5])
                    assert anon_rx==4096 and anon_rwx==0 and not libraries,(mode,anon_rx,anon_rwx,libraries)
                    assert prefix+p.stdout.read()==want and p.wait(timeout=3)==0
                    rows.append((mode,g,vals['Rss'],vals['Pss'],anon_rx,anon_rwx,len(libraries)))
                finally:
                    if p.poll() is None:p.kill();p.wait()
    with open(out,'w') as f:
        w=csv.writer(f);w.writerow(('mode','group','rss_kib','pss_kib','anonymous_rx_bytes','anonymous_rwx_bytes','shared_user_libraries'));w.writerows(rows)
def summary(out):
    xs=list(csv.DictReader(open(out)))
    keys={(x['mode'],int(x['group'])) for x in xs}
    assert len(xs)==len(keys) and keys=={(m,g) for m in ('a','b','f') for g in range(5)}
    print('mode,median_rss_kib,median_pss_kib,anonymous_rx_bytes,anonymous_rwx_bytes,shared_user_libraries,groups')
    for m in ('a','b','f'):
        ys=[x for x in xs if x['mode']==m]
        assert all((int(y['anonymous_rx_bytes']),int(y['anonymous_rwx_bytes']),int(y['shared_user_libraries']))==(4096,0,0) for y in ys)
        print(m,*[statistics.median(int(y[k]) for y in ys) for k in ('rss_kib','pss_kib','anonymous_rx_bytes','anonymous_rwx_bytes','shared_user_libraries')],len(ys),sep=',')
if __name__=='__main__':
    if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]))
    else:out=pathlib.Path(sys.argv[1]);run(out);summary(out)
