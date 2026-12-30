"""Actual hardware breakpoints and QEMU process loss for release commit phases."""
import os,time,struct,contextlib
import vm_release as v
import qualification as q
import release_oracle as o
import build_release as build
from release_media import make
P=(v.K,v.L)
PHASES=('rel_phase_payload_written','rel_phase_payload_flushed','rel_phase_payload_verified',
        'rel_phase_record_written','rel_phase_record_flushed','rel_phase_record_verified')
def interrupt(g):
    assert os.write(g.gtx,b'\x03')==1
    assert v.v.c.readn(g.grx,1)==b'$'
    b=bytearray()
    while (ch:=v.v.c.readn(g.grx,1))!=b'#':b.extend(ch)
    assert int(v.v.c.readn(g.grx,2),16)==sum(b)%256
    os.write(g.gtx,b'+')
    assert b.startswith(b'T'),b
def cut(target,mode,phase):
    efi,labels=build.artifact(mode,True)
    medium=bytes(make(efi))
    with contextlib.closing(v.Guest(target,command=medium,debug=True)) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        g.remote('c',run=True)
        deadline=time.monotonic()+20
        while g.log.stat().st_size<16:
            if time.monotonic()>deadline:raise TimeoutError(('debug marker',g.log.read_bytes(),g.serial))
            time.sleep(.01)
        mark=g.log.read_bytes();assert mark[:8]==b'PZRELDBG' and len(mark)==16,mark
        base=struct.unpack_from('<Q',mark,8)[0]
        interrupt(g)
        state=base+labels['release_state']
        assert g.regs()['R15']==state and g.memory(state+0xf00,1)==b'\0'
        pc=base+labels[PHASES[phase-1]]
        assert g.remote(f'Z1,{pc:x},1')=='OK'
        assert g.remote(f'M{state+0xf00:x},1:01')=='OK'
        assert g.remote('c').startswith('T05')
        assert g.regs()['RIP']==pc and g.regs()['CPL']==0
        assert struct.unpack('<Q',g.memory(state+0x1040,8))[0]==phase
        result=g.shutdown(kill=True)
    options=[phase] if phase not in (1,4) else [phase-1,phase]
    match=[x for x in options if result==o.expected_after(target,P,mode,x)]
    assert match,(mode,phase,options,o.inspect(result,P))
    selected=o.inspect(result,P).selected
    print(f'PASS actual hardware-breakpoint SIGKILL mode={mode}, phase={phase} ({PHASES[phase-1]}), observed prefix={match[-1]}, recovered={selected}, SHA256={v.digest(result)}')
    if selected is None:q.refuse_boot(result)
    else:v.boot(result,selected.active,full=False)
    return result
def run():
    blank=q.image('deployment')
    a=q.command(blank,1);b=q.command(a,2)
    for mode,initial,phases in [(1,blank,range(1,7)),(2,a,range(1,7)),(3,b,range(3,7))]:
        for phase in phases:cut(initial,mode,phase)
    print('PASS all 16 native cutpoints, fresh boot after every process loss')
if __name__=='__main__':run()
