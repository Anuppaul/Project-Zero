"""Actual QEMU abrupt-process-loss at trust publication cutpoints.

Debug-only manager exposes RIP labels; expected media = old image or one
canonical signed trust sector. Fresh guest boot and replays verify observed
persistent state. VM process-loss qualification, not physical torn writes.
"""
import contextlib,os,struct,time
import verify_n as q
import build_n
from release_media import make

PHASES=('auth_phase_written','auth_phase_flushed','auth_phase_verified')
def interrupt(g):
    assert os.write(g.gtx,b'\x03')==1
    assert q.vm.v.c.readn(g.grx,1)==b'$'
    b=bytearray()
    while (ch:=q.vm.v.c.readn(g.grx,1))!=b'#':b.extend(ch)
    assert int(q.vm.v.c.readn(g.grx,2),16)==sum(b)%256
    os.write(g.gtx,b'+')
    assert b.startswith(b'T'),b

def cut(o,target,mode,phase,e0,e1,version):
    assert o.state(target)==e0
    efi,labels=build_n.artifact(mode,debug=True)
    medium=bytes(make(efi))
    with contextlib.closing(q.vm.Guest(target,command=medium,debug=True)) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        g.remote('c',run=True)
        deadline=time.monotonic()+30
        while g.log.stat().st_size<16:
            if time.monotonic()>deadline:raise TimeoutError(g.log.read_bytes())
            time.sleep(.01)
        mark=g.log.read_bytes()
        assert mark[:8]==b'PZRELDBG' and len(mark)==16,mark
        base=struct.unpack_from('<Q',mark,8)[0]
        interrupt(g)
        state=base+labels['release_state']
        assert g.regs()['R15']==state and g.memory(state+0xf00,1)==b'\0'
        pc=base+labels[PHASES[phase-1]]
        assert g.remote(f'Z1,{pc:x},1')=='OK'
        assert g.remote(f'M{state+0xf00:x},1:01')=='OK'
        assert g.remote('c').startswith('T05')
        assert g.regs()['RIP']==pc and g.regs()['CPL']==0
        assert struct.unpack('<Q',g.memory(state+0x220028,8))[0]==phase
        result=g.shutdown(kill=True)
    changed=q.sector_replace(target,q.TRUST[(e1-1)&1],o.records[e1-1])
    if phase==1:
        assert result==target or result==changed
    else:q.rel.assert_equal_image(changed,result,'flushed trust cutpoint')
    epoch=o.state(result)
    assert epoch in ((e0,e1) if phase==1 else (e1,))
    q.boot(result,version,full=False)
    if mode==1:
        retry=q.operation(result,1,True,1)
        final=q.rel.expected_after(changed,q.PAYLOADS,1)
        q.rel.assert_equal_image(final,retry,'install retry after trust-only crash')
    elif epoch==e0:
        q.transition(o,result,mode,version,e0,e1)
    else:q.refuse(result,mode,'completed trust transition is not replayed')
    print(f'PASS actual QEMU hardware breakpoint SIGKILL mode={mode}, phase={phase}, recovered epoch={epoch}, disk SHA256={q.rel.digest(result)}',flush=True)
    return result

def run():
    o=q.PublicOracle()
    z=q.image('deployment')
    a=q.transition(o,z,1,1,0,1)
    b=q.transition(o,a,4,1,1,2)
    c=q.transition(o,b,2,2,2,2)
    for mode,target,e0,e1,version in ((1,z,0,1,None),(4,a,1,2,1),(5,c,2,3,2)):
        for phase in (1,2,3):
            cut(o,target,mode,phase,e0,e1,version)
    print('PASS all 9 trust publication QEMU process-loss cutpoints, fresh observed recovery',flush=True)

if __name__=='__main__':run()
