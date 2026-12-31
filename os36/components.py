"""Export and verify reusable literal code. Layout and relocation only."""
from apps36 import *
import hashlib
def export():
    a=f.k.Bytes()
    client.emit(a)
    # Only the application-specific activation target is external.
    external=[(pos,k) for pos,k in a.fix if k not in a.labels]
    assert len(external)==1 and external[0][1]=='activate'
    rel=external[0][0]
    a.labels['activate']=4096+rel+4
    code=a.finish()
    assert code[rel-1:rel+4]==bytes.fromhex('e800000000')
    manifest={'client.bin':{'exports':{name:a.labels[name]-4096 for name in ('submit','events')},
                            'rel32':{'activate':rel}},
              'controls.bin':{'exports':{'paint':0},'address':z.records.SDK}}
    data={'client.bin':code,'controls.bin':z.controls.body(f.k.Bytes)}
    mod,ps=packages()
    for name in NAMES[:2]:
        app=ps[name][256:256+struct.unpack_from('<I',ps[name],20)[0]]
        base=app.index(code[:rel])
        disp=struct.unpack_from('<i',app,base+rel)[0]
        target=base+rel+4+disp
        assert 32<=target<base and app[base+rel+4:base+len(code)]==code[rel+4:]
        print(name,len(app),'component offset',base,'callback',target)
    resident,labels=z.image(mod,'desktop36')
    assert resident.count(data['controls.bin'])==1
    for name,blob in data.items():
        manifest[name].update(bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest())
    data['components.json']=(json.dumps(manifest,indent=2)+'\n').encode()
    return data
if __name__=='__main__':
    for name,blob in export().items():
        dst=z.HERE/name
        if '--export' in sys.argv:
            with dst.open('xb') as out:out.write(blob)
        assert dst.read_bytes()==blob
        print(name,len(blob),t.sha(blob))
