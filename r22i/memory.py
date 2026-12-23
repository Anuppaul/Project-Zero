"""Live process maps after network completion, before blocked output drained."""
import pathlib,subprocess as sp,tempfile,csv,statistics,sys
from test import frame,expected
from bench import command,BUILDS,MODES
def run(out):
    data=bytes(range(256))*4096;want=expected(data);rows=[]
    for build in BUILDS:
        for mode in MODES:
            for g in range(5):
                with tempfile.TemporaryFile() as src:
                    src.write(frame(data));src.seek(0);p=sp.Popen(command(build,mode),stdin=src,stdout=sp.PIPE)
                    try:
                        prefix=p.stdout.read(16);assert prefix==want[:16] and p.poll() is None
                        proc=pathlib.Path(f'/proc/{p.pid}')
                        vals={l.split(':')[0]:int(l.split()[1]) for l in (proc/'smaps_rollup').read_text().splitlines() if l.startswith(('Rss:','Pss:'))}
                        anon_rx=0;rwx=0;libs=set();package_files=0
                        for l in (proc/'maps').read_text().splitlines():
                            c=l.split(maxsplit=5);a,b=(int(x,16) for x in c[0].split('-'))
                            if len(c)==5 and c[1]=='r-xp':anon_rx+=b-a
                            if 'w' in c[1] and 'x' in c[1]:rwx+=b-a
                            if len(c)==6 and c[5].startswith('/'):
                                if '.so' in pathlib.Path(c[5]).name or 'ld-linux' in c[5]:libs.add(c[5])
                                if pathlib.Path(c[5]).name=='network-sdk.bin':package_files+=1
                        assert anon_rx==(4096 if build=='embedded' else 12288) and rwx==0 and not libs and package_files==0,(build,anon_rx,rwx,libs,package_files)
                        assert prefix+p.stdout.read()==want and p.wait(timeout=3)==0
                        rows.append((build,mode,g,vals['Rss'],vals['Pss'],anon_rx,rwx,len(libs),package_files))
                    finally:
                        if p.poll() is None:p.kill();p.wait()
    with open(out,'w') as f:
        w=csv.writer(f);w.writerow(('build','mode','group','rss_kib','pss_kib','anonymous_rx_bytes','rwx_bytes','shared_user_libraries','package_file_mappings'));w.writerows(rows)
def summary(out):
    xs=list(csv.DictReader(open(out)));keys={(x['build'],x['mode'],int(x['group'])) for x in xs}
    assert len(xs)==len(keys) and keys=={(b,m,g) for b in BUILDS for m in MODES for g in range(5)}
    print('build,mode,median_rss_kib,median_pss_kib,anonymous_rx_bytes,rwx_bytes,shared_user_libraries,package_file_mappings,groups')
    for b in BUILDS:
        for m in MODES:
            ys=[x for x in xs if x['build']==b and x['mode']==m]
            assert all((int(y['anonymous_rx_bytes']),int(y['rwx_bytes']),int(y['shared_user_libraries']),int(y['package_file_mappings']))==(4096 if b=='embedded' else 12288,0,0,0) for y in ys)
            print(b,m,*[statistics.median(int(y[k]) for y in ys) for k in ('rss_kib','pss_kib','anonymous_rx_bytes','rwx_bytes','shared_user_libraries','package_file_mappings')],len(ys),sep=',')
if __name__=='__main__':
    if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]))
    else:out=pathlib.Path(sys.argv[1]);run(out);summary(out)
