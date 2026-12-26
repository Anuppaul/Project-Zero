"""External deterministic package and manifest creation; native code is copied unchanged."""
import argparse,gzip,hashlib,io,json,struct,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
VERSION='1.1.0-lab.1'
PARENT='c0d7f9308a58e3872674a8086e18ebe07abeac74'
ARCHIVE='project-zero-sdk-'+VERSION+'-linux-x86_64.tar.gz'
SAMPLES=[
 ('exportquery-v10','r26a/fixtures/v10.pzs','r26a/fixtures/v10.elf','r26a.pzc'),
 ('exportquery-v11','r26a/fixtures/v11.pzs','r26a/fixtures/v11.elf','r26a.pzc'),
 ('add64','r26a/fixtures/extended.pzs','r26a/fixtures/extended.elf','r26a-add64.pzc'),
 ('native-relay','r26b/fixtures/relay.pzs','r26b/fixtures/relay.elf','r26b.pzc'),
 ('service-probe','r26b/fixtures/probe.pzs','r26b/fixtures/probe.elf','r26b.pzc'),
 ('note-mirror','r26c/fixtures/mirror.pzs','r26c/fixtures/mirror.elf','r26b.pzc'),
 ('textcount','r26d/fixtures/textcount.pzs','r26d/fixtures/textcount','r26d.pzc'),
 ('signal-panel','r26e/fixtures/signal-panel.pzs','r26e/fixtures/signal-panel','r26e.pzc'),
 ('text-summary','r26f/fixtures/text-summary.pzs','r26f/fixtures/text-summary','catalog.pzc'),
 ('text-fingerprint','@fixtures/text-fingerprint.pzs','@fixtures/text-fingerprint','catalog.pzc'),
]
CATALOGS={
 'r26a.pzc':'r26a/fixtures/catalog.pzc','r26a-add64.pzc':'r26a/fixtures/extended.pzc',
 'r26b.pzc':'r26b/fixtures/services.pzc','r26d.pzc':'r26d/fixtures/text.pzc',
 'r26e.pzc':'r26e/fixtures/gui.pzc','catalog.pzc':'r26f/fixtures/lifecycle.pzc'}
NAMES={1:'sha256',2:'write32',3:'resolve',4:'network-sdk-v1.0-data',5:'network-sdk-v1.1-data',77:'add64',100:'read_some',101:'write_all',102:'pread_some',103:'pwrite_some',104:'monotonic_ns',105:'wait_fd_until',106:'utf8_count',107:'rect_hit',108:'x11_fill_rect',109:'toggle',110:'region_acquire',111:'region_release',112:'fd_acquire',113:'fd_release',114:'lifecycle'}
R23='r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
R23_FILES=['bin/local-exchange','bin/store-check','bin/store-commit','bin/store-get','bin/store-recover','bin/store-snapshot','lib/network-sdk-v1.0.bin','lib/network-sdk-v1.1.bin','ABI.md','DEPENDENCIES.md','licenses/CC-BY-4.0.txt','licenses/README.md']
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(o):return (json.dumps(o,sort_keys=True,indent=2)+'\n').encode()
def catalog(raw):
    magic,target,n,size,res=struct.unpack_from('<8s4I',raw)
    assert (magic,target,res)==(b'PZCAT01\0',1,0) and 1<=n<=64
    pos=24+56*n;assert pos+size==len(raw);out=[];last=0
    for i in range(n):
        id,v,count,al,k,r=struct.unpack_from('<6I',raw,24+i*56)
        b=raw[pos:pos+count];pos+=count
        assert id>last and v and count and al and al<=4096 and not al&(al-1) and k in (0,1) and r==0
        assert sha(b)==raw[48+i*56:80+i*56].hex()
        last=id;out.append(dict(id=id,name=NAMES[id],abi=v,size=count,alignment=al,section=['RX','R'][k],sha256=sha(b)))
    assert pos==len(raw);return out
def sources():
    return sorted(set(['LICENSE','NOTICE','r25g/pz-core','r26a/pz-sdk',R23,'r23a/profile.json','r25g/ABI.md','r26a/inventory.json','r26b/services.json']+
        ['r26'+c+'/ABI.md' for c in 'abcdef']+list(CATALOGS.values())+
        [p for _,req,exe,_ in SAMPLES for p in (req,exe) if not p.startswith('@')]))
def pack_bytes(files):
    raw=io.BytesIO()
    with tarfile.open(fileobj=raw,mode='w',format=tarfile.USTAR_FORMAT) as t:
        for name,(b,mode) in sorted(files.items()):
            ti=tarfile.TarInfo(name);ti.size=len(b);ti.mode=mode;ti.mtime=0
            t.addfile(ti,io.BytesIO(b))
    z=io.BytesIO()
    with gzip.GzipFile(filename='',mode='wb',fileobj=z,mtime=0,compresslevel=9) as g:g.write(raw.getvalue())
    return z.getvalue()
def build(root,fixtures,out):
    pins=json.loads((HERE/'SOURCE-PINS.json').read_text());assert pins['parent']==PARENT and set(pins['files'])==set(sources())
    def source(path):
        b=(root/path).read_bytes();assert sha(b)==pins['files'][path],path;return b
    files={};items=[]
    def add(path,b,mode,origin,kind,dependencies):
        assert path not in files;files[path]=(b,mode)
        items.append(dict(path=path,size=len(b),mode=mode,sha256=sha(b),source=origin,kind=kind,dependencies=dependencies))
    native=['Linux x86-64 syscalls; 4 KiB pages']
    for dst,src in [('bin/pz-sdk','r26a/pz-sdk'),('bin/pz-core','r25g/pz-core')]:add(dst,source(src),0o755,src,'native-tool',native)
    for dst,src in [('LICENSE','LICENSE'),('NOTICE','NOTICE'),('abi/core.md','r25g/ABI.md'),('abi/catalog-inventory.json','r26a/inventory.json'),('abi/services.json','r26b/services.json')]+[('abi/r26'+c+'.md','r26'+c+'/ABI.md') for c in 'abcdef']:
        add(dst,source(src),0o644,src,'documentation',[])
    for dst,src in [('README.md','KIT.md'),('abi/r26g.md','ABI.md')]:add(dst,(HERE/src).read_bytes(),0o644,'r26g/'+src,'documentation',[])
    profile={e['path']:e for e in json.loads(source('r23a/profile.json'))['entries']}
    with tarfile.open(fileobj=io.BytesIO(source(R23)),mode='r:gz') as t:
        for name in R23_FILES:
            m=t.getmember(name);b=t.extractfile(m).read();e=profile[name]
            assert m.isfile() and sha(b)==e['sha256'] and len(b)==e['size'] and m.mode==e['mode']
            dst='abi/r23a-'+name if name in ('ABI.md','DEPENDENCIES.md') else name
            add(dst,b,m.mode,R23+'!'+name,'native-tool' if name.startswith('bin/') else 'native-data' if name.startswith('lib/') else 'documentation',e['dependencies'])
    cats=[]
    for name,path in CATALOGS.items():
        b=source(path);catalog(b);add('catalogs/'+name,b,0o644,path,'catalog',[])
        cats.append(dict(path='catalogs/'+name,sha256=sha(b),entries=catalog(b)))
    canonical=next(x for x in cats if x['path']=='catalogs/catalog.pzc')
    examples=[]
    for name,req,exe,cat in SAMPLES:
        def get(p):return (fixtures/Path(p).name).read_bytes() if p.startswith('@') else source(p)
        reqb,elf=get(req),get(exe)
        cl=struct.unpack_from('<I',reqb,12)[0]
        assert reqb[:8]==b'PZSDK01\0' and reqb[40:40+cl]==files['catalogs/'+cat][0] and elf[:4]==b'\x7fELF'
        deps=native+(['trusted X11 display'] if name=='signal-panel' else ['R23-A static store/local exchange, SSE4.2'] if name=='note-mirror' else [])
        add('requests/'+name+'.pzs',reqb,0o644,req.replace('@','r26g/'),'request',[])
        add('examples/'+name,elf,0o755,exe.replace('@','r26g/'),'native-example',deps)
        examples.append(dict(name=name,request='requests/'+name+'.pzs',elf='examples/'+name,catalog='catalogs/'+cat,pin=sha(files['catalogs/'+cat][0]),elf_sha256=sha(elf),canonical_compatible=name!='add64'))
    manifest=dict(format='PZSDK-KIT-1',version=VERSION,parent=PARENT,target='Linux x86-64 SysV 4 KiB',status='bounded-lab-only',canonical_catalog=canonical['path'],canonical_sha256=canonical['sha256'],catalogs=cats,examples=examples,files=sorted(items,key=lambda e:e['path']))
    mb=dump(manifest);files['manifest.json']=(mb,0o644);z=pack_bytes(files)
    out.mkdir(parents=True,exist_ok=True);(out/ARCHIVE).write_bytes(z);(out/'manifest.json').write_bytes(mb)
    (out/'SHA256SUMS').write_text(sha(z)+'  '+ARCHIVE+'\n'+sha(mb)+'  manifest.json\n')
    print('kit',len(z),'bytes;',len(files),'files;',sum(len(b) for b,m in files.values()),'installed file bytes; manifest',sha(mb))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=HERE.parent);p.add_argument('--fixtures',type=Path,default=HERE/'fixtures');p.add_argument('--out',type=Path,required=True);a=p.parse_args();build(a.root.resolve(),a.fixtures.resolve(),a.out.resolve())
