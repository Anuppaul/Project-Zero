"""Actual QEMU/GDB hardware cutpoint, persisted target, and native retry oracle."""
import os,time,struct,contextlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build_provision as b
import qualification as q
import provision_oracle as o
v=q.v
from release_media import make
PHASES=('prov_phase_preflight','prov_phase_data_written','prov_phase_data_flushed',
        'prov_phase_header_written','prov_phase_flushed','prov_phase_verified',
        'prov_phase_identity_written','prov_phase_identity_flushed','prov_phase_identity_verified')
def interrupt(g):
    assert os.write(g.gtx,b'\x03')==1
    assert v.v.c.readn(g.grx,1)==b'$'
    out=bytearray()
    while (ch:=v.v.c.readn(g.grx,1))!=b'#':out.extend(ch)
    assert int(v.v.c.readn(g.grx,2),16)==sum(out)%256
    os.write(g.gtx,b'+');assert out.startswith(b'T'),out
def prefix(initial,phase,index):
    canonical=bytearray(o.canonical());canonical[100000*512:100001*512]=b.CLAIM
    raw=bytearray(initial);chunks=128;size=512*1024
    if phase>=2:
        last=index if phase==2 else chunks-1
        for i in range(1,last+1):raw[i*size:(i+1)*size]=canonical[i*size:(i+1)*size]
    if phase>=4:raw[:size]=canonical[:size]
    if phase>=7:raw[100000*512:100001*512]=b.FINAL
    return bytes(raw)
def cut(initial,phase):
    efi,labels=b.artifact(True);medium=bytes(make(efi))
    with contextlib.closing(v.Guest(initial,command=medium,debug=True)) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        g.remote('c',run=True);deadline=time.monotonic()+30
        while g.log.stat().st_size<16:
            if time.monotonic()>deadline:raise TimeoutError(('debug marker',g.log.read_bytes()))
            time.sleep(.01)
        mark=g.log.read_bytes();assert mark[:8]==b'PZPRVDBG' and len(mark)==16,mark
        base=struct.unpack_from('<Q',mark,8)[0];interrupt(g)
        state=base+labels['release_state'];assert g.regs()['R15']==state
        assert g.memory(state+0xf00,1)==b'\0'
        pc=base+labels[PHASES[phase-1]]
        assert g.remote(f'Z1,{pc:x},1')=='OK'
        assert g.remote(f'M{state+0xf00:x},1:01')=='OK'
        assert g.remote('c').startswith('T05')
        assert g.regs()['RIP']==pc and g.regs()['CPL']==0
        assert struct.unpack('<Q',g.memory(state+0x1008,8))[0]==phase
        index=struct.unpack('<Q',g.memory(state+0x1020,8))[0]
        result=g.shutdown(kill=True)
    options=[prefix(initial,phase,index)]
    if phase in (2,4,7):
        # Returned writes may already be visible even before flush. Allow
        # either exact prefix, not arbitrary corruption or physical guarantees.
        options.append(prefix(initial,phase-1,index))
    assert any(result==x for x in options),(phase,index,v.digest(result),[v.digest(x) for x in options])
    if result[100000*512:100001*512]==b.CLAIM:
        o.assert_partial(initial,result)
        complete=q.operation(result)
        assert complete==o.canonical()
    else:
        o.assert_completed(initial,result)
        q.operation(result,False)
    print(f'PASS actual SIGKILL provision phase={phase} label={PHASES[phase-1]} chunk={index} digest={v.digest(result)} native reboot/retry exact')
    return result
def run(phases):
    claim=o.claimed_target()
    for phase in phases:cut(claim,phase)
    print('PASS all requested native cutpoints:',list(phases))
if __name__=='__main__':
    import argparse
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('phase',type=int,nargs='*',default=list(range(1,10)))
    run(arg.parse_args().phase)
