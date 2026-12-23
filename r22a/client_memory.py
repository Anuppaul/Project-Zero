#!/usr/bin/env python3
"""Blocked-client RSS/PSS and mapped shared-library file inventory."""
import csv,pathlib,socket,subprocess,time
from test import listener,allrecv,packet,result,ROOT
data=bytes(range(64))
out=ROOT/'run'
with (out/'client-memory.csv').open('w') as f,(out/'mapped-libraries.csv').open('w') as g:
    w=csv.writer(f);w.writerow(['trial','build','client_blocked_rss_kib','client_blocked_pss_kib'])
    m=csv.writer(g);m.writerow(['build','library_basename','file_bytes','mapped_virtual_bytes'])
    for i in range(12):
        for build in (('native','c') if i%2==0 else ('c','native')):
            exe=ROOT/('client' if build=='native' else 'run/c-client')
            with listener() as ls:
                p=subprocess.Popen([exe,str(ls.getsockname()[1])],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                try:
                    p.stdin.write(data);p.stdin.close()
                    with ls.accept()[0] as conn:
                        conn.settimeout(3);assert allrecv(conn)==packet(data)
                        # Peer holds response until /proc sampling; client is in socket read.
                        vals={}
                        for line in pathlib.Path(f'/proc/{p.pid}/smaps_rollup').read_text().splitlines():
                            if line.startswith(('Rss:','Pss:')):k,v,_=line.split();vals[k[:-1]]=int(v)
                        w.writerow([i,build,vals['Rss'],vals['Pss']])
                        if i==0:
                            libs={}
                            for line in pathlib.Path(f'/proc/{p.pid}/maps').read_text().splitlines():
                                parts=line.split(maxsplit=5)
                                if len(parts)!=6:continue
                                path=pathlib.Path(parts[-1])
                                if not (path.name.startswith('libc.so') or path.name.startswith('ld-linux')):continue
                                a,b=(int(x,16) for x in parts[0].split('-'))
                                libs[path]=libs.get(path,0)+b-a
                            if not libs:m.writerow([build,'none',0,0])
                            else:
                                for path,size in sorted(libs.items()):m.writerow([build,path.name,path.stat().st_size,size])
                        conn.sendall(result(data));conn.shutdown(socket.SHUT_WR)
                        assert p.stdout.read()==result(data) and p.stderr.read()==b'' and p.wait(timeout=5)==0
                finally:
                    if p.poll() is None:p.kill();p.wait()
                    p.stdout.close();p.stderr.close()
print('24 additional checked blocked-client snapshots')
