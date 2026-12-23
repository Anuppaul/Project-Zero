"""Independent catalog parser and byte-provenance check; never executes input."""
import pathlib,struct,hashlib,json
R=pathlib.Path(__file__).resolve().parent
SOURCES=('r22d2/bootstrap.bin','r22f/engine.bin','r22g/engine.bin')
NAMES=('bootstrap','receiver','client')
MAPS=('r22d2/bootstrap.map','r22f/engine.map','r22g/engine.map')
EXPORTS=(('boot',1,'boot'),('receiver.init',2,'engine.init'),('receiver.step',2,'engine.step'),('client.init',3,'engine.init'),('client.step',3,'engine.step'))
def check(data,manifest):
    def need(ok):
        if not ok:raise ValueError('catalog identity/layout mismatch')
    def sha(b):return hashlib.sha256(b).hexdigest()
    need(len(data)>=160)
    magic,major,minor,h,total,nc,ne=struct.unpack_from('<8s6I',data)
    need((magic,major,minor,h,total,nc,ne)==(b'PZNETSDK',1,0,160,len(data),3,5))
    comps=[];cursor=h
    for i,(path,name) in enumerate(zip(SOURCES,NAMES),1):
        cid,abi,off,size=struct.unpack_from('<4I',data,32+16*(i-1))
        expected=(cursor+15)&~15
        source=(R.parent/path).read_bytes()
        frozen={p:s for s,p in (l.split() for l in (R.parent/path.split('/')[0]/'SHA256SUMS').read_text().splitlines())}
        need(sha(source)==frozen[path])
        need((cid,abi,off,size)==(i,1,expected,len(source)))
        need(off+size<=total and data[cursor:off]==bytes(off-cursor) and data[off:off+size]==source)
        comps.append(dict(id=i,name=name,abi=1,offset=off,size=size,sha256=sha(source),source=path))
        cursor=off+size
    need(cursor==total)
    exports=[]
    for i,(name,cid,label) in enumerate(EXPORTS,1):
        eid,abi,off,component=struct.unpack_from('<4I',data,80+16*(i-1))
        offsets={k:int(v,16) for v,k in (l.split() for l in (R.parent/MAPS[cid-1]).read_text().splitlines())}
        expected=comps[cid-1]['offset']+offsets[label]
        need((eid,abi,off,component)==(i,1,expected,cid))
        need(off<comps[cid-1]['offset']+comps[cid-1]['size'])
        exports.append(dict(id=i,name=name,abi=1,component=cid,offset=off))
    need(manifest==dict(format='PZNETSDK',major=1,minor=0,header_bytes=h,total_bytes=total,sha256=sha(data),components=comps,exports=exports))
    return exports
if __name__=='__main__':
    data=(R/'network-sdk.bin').read_bytes();m=json.loads((R/'catalog.json').read_text())
    print('verified 3 exact frozen components, 5 exports, alignment/padding and catalog SHA-256',check(data,m))
