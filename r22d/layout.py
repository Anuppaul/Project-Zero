"""Pack existing literal bytes and new literal wrappers; no assembler/compiler."""
import pathlib,struct,sys,hashlib
ROOT=pathlib.Path(__file__).resolve().parent
import importlib.util
spec=importlib.util.spec_from_file_location('r22c_layout',ROOT.parent/'r22c'/'layout.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
Image,build=prior.Image,prior.build
def component():
    raw,m=build('client')
    start=m['policy']
    core=raw[start:]
    # Preserve all internal rel32s; compact the only private-context displacements.
    patches={bytes.fromhex('8b8b40100000'):bytes.fromhex('8b8b0c000000'),
             bytes.fromhex('48898338100000'):bytes.fromhex('48898310000000'),
             bytes.fromhex('488b9338100000'):bytes.fromhex('488b9310000000')}
    for old,new in patches.items():
        assert core.count(old)==1
        core=core.replace(old,new)
    a=Image();a.b.extend(core)
    a.labels.update({k:v-start for k,v in m.items() if v>=start})
    h,L,j=a.h,a.label,a.rel
    call=lambda t:j('e8',t)
    nz=lambda t:j('0f85',t)
    z=lambda t:j('0f84',t)
    # init(ctx,size,version,fd,pin); invalidate only a valid-sized ctx.
    L('sdk.init')
    h('4885ff');z('sdk.bad')
    h('83fe20');nz('sdk.bad')
    h('53 4154 4155 4889fb 4189cc 4589c5 48c70300000000 48c7430800000000 48c7431000000000 48c7431800000000')
    h('83fa01');nz('sdk.init.bad')
    h('4183fc03');j('0f8c','sdk.init.bad')
    h('4585ed');j('0f88','sdk.init.bad')
    h('44896308 44896b0c')
    call('start');h('85c0');nz('sdk.init.bad')
    h('4489e7');call('peer');h('85c0');nz('sdk.init.bad')
    h('4489e7');call('adopt');h('85c0');j('0f88','sdk.init.bad')
    h('c70301000000 c7430420000000 31c0');j('e9','sdk.init.ret')
    L('sdk.init.bad');h('b8ffffffff')
    L('sdk.init.ret');h('415d 415c 5b c3')
    # span wrappers: validate context and bound; preserve RBX.
    for name,target in [('recv','fill'),('send','send'),('eof','eof')]:
        L('sdk.'+name)
        h('4885ff');z('sdk.bad')
        h('53 4889fb')
        h('833b01');nz('sdk.invalid')
        h('837b0420');nz('sdk.invalid')
        h('837b0803');j('0f8c','sdk.invalidate')
        h('48837b1800');nz('sdk.invalidate')
        if name=='eof':
            h('4883ec10 4889e6 8b7b08');call(target);h('4883c410')
        else:
            h('4881fa00100000');j('0f87','sdk.invalidate')
            h('4885d2');z('sdk.'+name+'.go')
            h('4885f6');z('sdk.invalidate')
            L('sdk.'+name+'.go');h('8b7b08');call(target)
        h('85c0');nz('sdk.invalidate')
        h('31c0 5b c3')
    L('sdk.invalidate');h('48c70300000000')
    L('sdk.invalid');h('5b')
    L('sdk.bad');h('b8ffffffff c3')
    return a.finish(),{k:v for k,v in a.labels.items() if k.startswith('sdk.') and k in ('sdk.init','sdk.recv','sdk.send','sdk.eof')}
if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
    out.mkdir(parents=True,exist_ok=True)
    b,m=component()
    (out/'network.bin').write_bytes(b)
    (out/'network.hex').write_text(b.hex(' ')+'\n')
    (out/'network.map').write_text(''.join(f'{v:04x} {k}\n' for k,v in m.items()))
    print(len(b),hashlib.sha256(b).hexdigest())
