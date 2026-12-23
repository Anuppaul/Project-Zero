"""Diagnostic native manager live memory after staged file fsync, before rename."""
import pathlib,csv,sys,tempfile,subprocess as sp,statistics,signal
from test import R,VERSIONS,RAW,stop_at,active,stage,result
OPS=('i','u','r')
def run(out):
    rows=[]
    for op in OPS:
        old=None if op=='i' else int(op=='r');new=int(op=='u')
        for g in range(5):
            with tempfile.TemporaryDirectory() as d:
                if old is not None:result(d,'i',VERSIONS[0],0)
                if old==1:result(d,'u',VERSIONS[1],0)
                p=sp.Popen([R/'lifecycle-before',d,op,VERSIONS[new]])
                try:
                    stop_at(p);active(d,old);stage(d,new)
                    proc=pathlib.Path(f'/proc/{p.pid}')
                    vals={l.split(':')[0]:int(l.split()[1]) for l in (proc/'smaps_rollup').read_text().splitlines() if l.startswith(('Rss:','Pss:'))}
                    anon_rx=0;rwx=0;libs=set();pkgmaps=0
                    for l in (proc/'maps').read_text().splitlines():
                        c=l.split(maxsplit=5);a,b=(int(x,16) for x in c[0].split('-'))
                        if len(c)==5 and c[1]=='r-xp':anon_rx+=b-a
                        if 'w' in c[1] and 'x' in c[1]:rwx+=b-a
                        if len(c)==6 and c[5].startswith('/'):
                            if '.so' in pathlib.Path(c[5]).name or 'ld-linux' in c[5]:libs.add(c[5])
                            if pathlib.Path(c[5]).name.endswith('.pkg') or 'network-sdk' in c[5]:pkgmaps+=1
                    assert anon_rx==(8192 if op=='i' else 16384) and rwx==0 and not libs and pkgmaps==0
                    rows.append((op,g,vals['Rss'],vals['Pss'],anon_rx,rwx,len(libs),pkgmaps))
                finally:
                    p.kill();assert p.wait(timeout=3)==-signal.SIGKILL
                active(d,old);stage(d,new)
    with open(out,'w') as f:
        w=csv.writer(f);w.writerow(('operation','group','rss_kib','pss_kib','anonymous_rx_bytes','rwx_bytes','shared_user_libraries','package_file_mappings'));w.writerows(rows)
def summary(path):
    rows=list(csv.DictReader(open(path)));keys={(x['operation'],int(x['group'])) for x in rows}
    assert len(rows)==len(keys) and keys=={(o,g) for o in OPS for g in range(5)}
    print('operation,median_rss_kib,median_pss_kib,anonymous_rx_bytes,rwx_bytes,shared_user_libraries,package_file_mappings,groups')
    for op in OPS:
        ys=[x for x in rows if x['operation']==op]
        assert all((int(y['anonymous_rx_bytes']),int(y['rwx_bytes']),int(y['shared_user_libraries']),int(y['package_file_mappings']))==(8192 if op=='i' else 16384,0,0,0) for y in ys)
        print(op,*[statistics.median(int(y[k]) for y in ys) for k in ('rss_kib','pss_kib','anonymous_rx_bytes','rwx_bytes','shared_user_libraries','package_file_mappings')],len(ys),sep=',')
if __name__=='__main__':
    if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]))
    else:out=pathlib.Path(sys.argv[1]);run(out);summary(out)
