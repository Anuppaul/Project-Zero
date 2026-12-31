"""Fresh QEMU and swtpm processes per boot. No TPM snapshots or guest writes by the oracle."""
from pathlib import Path
import importlib.util,tempfile,struct,sys
spec=importlib.util.spec_from_file_location('r33e_test',Path(__file__).with_name('vm_check.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def main(which):
    mod,ps=m.fixtures()
    two={2:'alpha001',3:'beta0001'}
    with tempfile.TemporaryDirectory() as state:
        assert m.nv(state,mod)==m.genesis(mod)
        def boot(mode,want,raw=None,ram=256):
            disk=m.run(mod,ps,m.medium(mode,ps,raw),mode,want,state,ram)
            gen,c=m.snapshot(disk)
            actual=m.nv(state);assert actual==m.sha(c[16:48]+m.sha(c))
            print('NV',gen,actual.hex(),flush=True)
            return disk
        raw=boot('install',two)
        if which=='replay':
            old=boot('witness',{2:'alpha001'},raw)
            assert m.image(mod,'witness')[0]==m.image(mod,'rollback')[0]
            current=boot('advance',{},raw)
            anchored=m.nv(state)
            def reject(z,name):
                assert m.run(mod,ps,z,'rollback',{},state)==z
                assert m.nv(state)==anchored
                print('PASS',name,'NV unchanged',anchored.hex(),flush=True)
            reject(old,'exact older disk and identical EFI')
            reject(m.medium('rollback',ps),'erased catalog')
            z=bytearray(m.medium('rollback',ps,current))
            # Same generation with valid FNV seal but a different version floor.
            at=192*512
            z[at+512+3076]^=1
            seal=struct.pack('<8sQQ',b'PZSEAL05',5,m.fnv(z[at+512:at+11*512]))
            z[at:at+32]=seal+struct.pack('<Q',m.fnv(seal))
            assert m.snapshot(z)[0]==5
            reject(bytes(z),'re-sealed different generation-five catalog')
            z=bytearray(current);z[256*512:305*512]=ps['altalpha']
            assert ps['altalpha'][:256]==ps['alpha001'][:256] and ps['altalpha']!=ps['alpha001']
            boot('samebody',{},z)
            print('PASS independently valid same-header signed package substitution refused')
            boot('reboot',two,current)
            with tempfile.TemporaryDirectory() as empty:
                for engine in (None,empty):
                    assert m.run(mod,ps,old,'rollback',{},engine)==old
                    print('PASS missing device' if engine is None else 'PASS unprovisioned NV')
            assert m.nv(state)==anchored
        else:
            lone={2:'beta0002'}
            for mode,want in [('enumerate',{2:'gamma001'}),('oversize',{}),('rotate',{2:'alpha001',3:'beta0002'}),('revoke',{3:'beta0002'}),('revoked',lone),('reject',lone),('query',lone),('keycheck',lone),('missing',lone),('replace',{2:'alpha002',3:'beta0002'}),('uninstall',{3:'beta0002'}),('restore',{2:'alpha003',3:'beta0002'})]:
                raw=boot(mode,want,raw,384 if mode=='rotate' else 256)
            z=bytearray(raw);z[256*512+5000]^=1
            boot('corrupt',lone,z)
if __name__=='__main__':
    assert sys.argv[1] in ('replay','lifecycle')
    main(sys.argv[1])
