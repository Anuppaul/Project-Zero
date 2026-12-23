#!/usr/bin/env python3
"""Cross native/C client and server (both directions)."""
import subprocess,random
from test import ROOT,freeport,result
R=random.Random(2203)
pairs=[(ROOT/'client',ROOT/'run/c-server'),(ROOT/'run/c-client',ROOT/'server')]
n=0
for c,s in pairs:
    for data in (b'',b'abc',bytes(range(256)),R.randbytes(4096)):
        port=str(freeport());p=subprocess.Popen([s,port],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            assert p.stdout.readline()==b'READY\n'
            q=subprocess.run([c,port],input=data,capture_output=True,timeout=5)
            assert q.returncode==0 and q.stdout==result(data) and q.stderr==b''
            assert p.wait(timeout=5)==0 and p.stdout.read()==b'' and p.stderr.read()==b''
            n+=1
        finally:
            if p.poll() is None:p.kill();p.wait()
            p.stdout.close();p.stderr.close()
print(n,'native/C cross-paired exchanges')
