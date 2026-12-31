"""Missing hardware, wrong media, damaged data, write failure and PCM loopback."""
from check38 import *

def run(case):
    mod,ps=packages()
    with tempfile.TemporaryDirectory() as tmp,profile():
        path=Path(tmp);state=str(path/'tpm');Path(state).mkdir()
        assert m.nv(state,mod)==m.genesis(mod)
        installed=t.run(2,mod,ps,medium('catalog36',ps),'catalog36',{},state)
        raw=desktop_media(installed);nv=m.nv(state)
        devices={'duplex':'uls','missing':'','unmarked':'uns','corrupt':'uns','readonly':'uns'}[case]
        initial=bytearray(fixture38())
        if case=='unmarked':initial[0]^=1
        if case=='corrupt':
            initial[4096:4608]=sector('retained')
            initial[4113]^=1
        (path/'nv.img').write_bytes(initial)
        with boot38(path,2,mod,raw,state,devices,case=='readonly') as (g,p,bounds):
            x=Test(g,p,bounds,ps,raw)
            if case=='duplex':
                x.step('f7',event='PCM capture requested')
                g.qmp('cont')
                old.ready(g,p,bounds,lambda:x.u(0x88)==1 and x.u(0x80)==1)
                assert x.u(0xa8)==1 and x.u(0xac)&7==7 and not x.u(0xb0)
                adc=g.memory(p+D+0x13000,16384)
                dac=g.memory(p+D+0xd000,16384)
                assert adc==dac==input_signal(),(t.sha(adc),t.sha(dac))
                print('PASS 4096 frames input + loopback buffers',t.sha(adc))
            else:
                if case=='missing':
                    assert not any(g.memory(p+D+16,36))
                    x.step('f5',event='Device unavailable')
                x.files()
                if case in ('missing','unmarked'):
                    x.step('f2',event='Device unavailable')
                    x.step('f4',event='Device unavailable')
                    if case=='missing':assert b.q(g,p,0x1990a8)>=12
                    else:assert x.u(0xc0)==0x80000007
                elif case=='corrupt':
                    x.step('f4',event='Invalid NVMe record')
                    assert x.u(0xc0)==9
                else:
                    x.step('f2',event='Device error / F8 reset')
                    assert x.u(0xc0)==0x80000009 and x.u(0xc8)&0xfffe
                    print('write completion status',hex(x.u(0xc8)))
                    x.step('f8',event='Controller reset requested')
                    assert x.u(0xc0)==9
                assert not x.u(0xe0) and not x.u(0xe4)
                x.step('esc',2)
                x.step('f1',1)
        if case=='duplex':
            render=(path/'render.raw').read_bytes()
            assert render.count(adc)==1 and not any(render.replace(adc,b'')),(len(render),render.find(adc))
            print('PASS ALSA file sink exact stereo capture',t.sha(adc))
        assert m.nv(state)==nv and (path/'nv.img').read_bytes()==initial
        print('PASS',case,len(x.frames),'frames, unchanged TPM, PZFS and NVMe fixture',t.sha(initial))
if __name__=='__main__':run(sys.argv[1])
