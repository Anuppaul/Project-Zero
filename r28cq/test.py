"""Generated xauth files; no real user cookie or owner witness."""
import os
import pathlib
import socket
import subprocess as sp
import sys
import tempfile
import owner_session_fix as F

def need(ok,msg):
    if not ok:raise AssertionError(msg)
def refused(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('unexpected admission')

def numeric(family,address,number,cookie):
    fields=(address,number,b'MIT-MAGIC-COOKIE-1',cookie)
    return (' '.join([f'{family:04x}',*(f'{len(x):04x} {x.hex()}' for x in fields)])+'\n').encode()

def main():
    b=F.load_frozen();k=bytes(range(16));other=bytes(reversed(k))
    row=lambda name,value: name+b' MIT-MAGIC-COOKIE-1 '+value.hex().encode()+b'\n'
    explicit=row(b'host/unix:0',k)
    blank=row(b'host/unix:',k)
    second=row(b'#ffff#:',k)
    need(F.cookie_from_selected_output(explicit,'0')==k,'exact')
    need(F.cookie_from_selected_output(blank+second,'0')==k,'empty suffix')
    need(F.cookie_from_selected_output(explicit+blank+second,'0')==k,'mixed')
    need(F.cookie_from_selected_output(blank.upper().replace(b'HOST/UNIX',b'host/unix')+second,'0')==k,'normalized')
    refused(lambda:b.cookie_from_output(blank+second,'0'))
    print('frozen rejection reproduced; exact, blank, mixed and duplicate cookie values accepted by corrected selected-record parser')
    for raw in (b'',row(b'host:1',k),blank+row(b'host:1',k),blank+row(b'host:',other),explicit+row(b'host:',other),b': MIT-MAGIC-COOKIE-1 '+k.hex().encode()+b'\n',blank[:-2],blank+b'junk\n',b'x'*65537,blank.replace(b'host/unix:',b'host\x7f:'),blank.replace(b'MIT-MAGIC-COOKIE-1',b'OTHER')):
        refused(lambda raw=raw:F.cookie_from_selected_output(raw,'0'))
    for number in ('','00','-1','0.1','1234','localhost:0'):
        refused(lambda number=number:F.cookie_from_selected_output(blank,number))
    print('11 malformed, unrelated, ambiguous or overbound query outputs and six invalid numbers refused')
    # Real xauth list selection, entirely synthetic authority file. No xauth
    # add/remove to any existing config, no real cookie printed or returned.
    with tempfile.TemporaryDirectory() as td:
        file=pathlib.Path(td)/'auth';file.touch(mode=0o600)
        host=socket.gethostname().encode()
        old=os.environ.get('XAUTHORITY')
        os.environ['XAUTHORITY']=str(file)
        try:
            def merge(data):
                z=sp.run(['/usr/bin/xauth','-f',str(file),'nmerge','-'],input=data,capture_output=True,timeout=8)
                need(z.returncode==0,'generated authority merge')
            merge(numeric(256,host,b'',k)+numeric(65535,b'',b'',k))
            for display in (':0',':9'):
                raw=b.xauth_output(display)
                need(len(raw.splitlines())==2 and all(line.split()[0].endswith(b':') for line in raw.splitlines()),'actual empty-number selection')
                refused(lambda:b.cookie_from_output(raw,b.display_number(display)))
                need(F.cookie_from_selected_output(raw,b.display_number(display))==k,'actual selected wildcard')
            print('actual xauth selected two empty-number records for :0 and :9; frozen refusal and corrected unique normalization')
            merge(numeric(256,host,b'0',k))
            raw=b.xauth_output(':0')
            need(any(line.split()[0].endswith(b':0') for line in raw.splitlines()),'explicit record')
            need(F.cookie_from_selected_output(raw,'0')==k,'actual mixed query')
            print('actual xauth mixed explicit and empty-number records normalize only identical values')
            merge(numeric(256,host,b'0',other))
            refused(lambda:F.cookie_from_selected_output(b.xauth_output(':0'),'0'))
            need(F.cookie_from_selected_output(b.xauth_output(':9'),'9')==k,'unrelated exact record excluded')
            print('actual xauth distinct matching cookie values refused; unrelated explicit display excluded')
        finally:
            if old is None:os.environ.pop('XAUTHORITY',None)
            else:os.environ['XAUTHORITY']=old
    # Local platform probe blocked when no display, still no bypass.
    env=os.environ.copy();env.pop('DISPLAY',None)
    q=sp.run([sys.executable,'-B',str(F.ROOT/'r28cq/owner_session_fix.py'),'preflight'],env=env,capture_output=True,timeout=10)
    import json
    result=json.loads(q.stdout)
    need(q.returncode==3 and result['status']=='BLOCKED' and not result['authorized_cookie_and_images'],'missing display refused')
    print('actual wrapper preflight with DISPLAY absent blocked, strict exit3')
    with b.pinned(b.PINS) as images:
        need(set(images)==set(b.PINS),'frozen image inventory')
    print('all eight unchanged native images pinned and sealed')
    print('NO PHYSICAL WITNESS; PRODUCTION NOT_ACCEPTED')

if __name__=='__main__':main()
