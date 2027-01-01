"""Owner transport for disposable persistent R43-I labs. Never pass physical media."""
import argparse,fcntl,json
from lab43i import *
from home43i import desktop
from media43h import regular

MANIFEST='lab43i.json'
FIXED=('spare.img','nv.img','rescue.img')

def prepare(root,n):
    b.capacity(n)
    root.mkdir(mode=0o700)
    with fixture(root,n) as m:
        assert m.raw==(root/'work.img').read_bytes()
        info=dict(profile='R43-I',sectors=n,eui=m.eui,pair=m.pair.hex(),frame=m.frame,
                  anchor=m.anchor.hex(),spent=m.info['spent'].hex(),catalog=m.catalog.hex(),
                  immutable={name:sha((root/name).read_bytes()) for name in FIXED})
        with (root/MANIFEST).open('x') as f:json.dump(info,f,sort_keys=True,indent=2)
        print('PREPARED',n,m.frame)

class Owner(base.Machine):
    def __init__(self,root,info,srv):
        if root.stat().st_mode&0o077 or info['profile']!='R43-I':raise ValueError('private lab required')
        for name in FIXED:
            if sha(regular(root/name).read_bytes())!=info['immutable'][name]:raise ValueError('changed media')
        tpm=root/'tpm'
        if tpm.is_symlink() or not tpm.is_dir() or not any(tpm.iterdir()):raise ValueError('missing TPM')
        for name in tpm.iterdir():regular(name)
        for name in ('mail.img','serial.log'):
            if os.path.lexists(root/name):regular(root/name)
        n=info['sectors']
        b.capacity(n)
        for name,size in [('release.img',n),('replica.img',n-33-FIRST+8),('work.img',16384)]:
            if regular(root/name).stat().st_size!=size*512:raise ValueError('incorrect capacity')
        regular(root/'vars.fd')
        self.path,self.srv,self.state=root,srv,str(tpm)
        self.disk,self.sectors,self.eui=root/'release.img',n,info['eui']
        self.frame,self.info=info['frame'],{'spent':bytes.fromhex(info['spent'])}
        self.pair,self.anchor,self.catalog=[bytes.fromhex(info[k]) for k in ['pair','anchor','catalog']]
        self.raw=(root/'work.img').read_bytes()
        _,self.ps=lab.packages()

def name(s):
    if not s:raise ValueError('supply a name')
    raw=s.encode()
    if len(raw)>63 or b'\0' in raw:raise ValueError('use 1 to 63 bytes without NUL')
    return raw

def owner(m,args):
    op=args.action
    if op=='boot':return desktop(m)
    kw={}
    if op in ['put','get','rename','delete','import-home','export-home']:kw['name']=name(args.name)
    if op=='rename':kw['other']=name(args.to)
    if op=='put':
        with regular(args.file).open('rb') as f:value=f.read(LIMIT+1)
        if len(value)>LIMIT:raise ValueError('file exceeds 1 MiB')
        kw['value']=value
    if op=='get' and os.path.lexists(args.file):raise FileExistsError('choose an unused output file')
    if op=='grow':kw['size']=args.pages
    if op in ('import-home','export-home'):
        if args.record is None or args.desktop_gen is None:raise ValueError('require --record and --desktop-gen')
        kw.update(size=args.record,desktop_gen=args.desktop_gen)
    original=m.raw
    run(m,op,args.generation,**kw)
    if m.raw!=original:
        with tempfile.TemporaryDirectory(dir=m.path) as td:
            new=Path(td)/'work.img'
            new.write_bytes(m.raw)
            os.replace(new,m.path/'work.img')
    if op=='get':
        reply=(m.path/'mail.img').read_bytes()
        live,_,length,pages=struct.unpack_from('<4I',reply,4095*512)
        assert live==1 and length<=pages*4096<=LIMIT
        value=reply[4096*512:4096*512+length]
        with args.file.open('xb') as out:out.write(value)
        print('EXTRACTED',length,sha(value))
    if op=='list':
        buf=(m.path/'mail.img').read_bytes()[4096*512:4096*512+SLOT]
        generation,quota,used=struct.unpack_from('<QII',buf,40)
        assert generation==args.generation and buf[32:40]==b'PZFSI001'
        assert hashlib.sha256(buf[:32]+hashlib.sha256(buf).digest()).digest()==user_nv(m)
        print('VOLUME_PAGES',generation,used,quota,struct.unpack_from('<I',buf,72)[0])
        for off in range(512,len(buf),128):
            live,page,size,count,nm=struct.unpack_from('<4I64s',buf,off)
            if live:print('FILE',page,count,size,repr(nm.rstrip(b'\0').decode(errors='backslashreplace')))

def main():
    if not __debug__:raise SystemExit('run with Python assertions enabled')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('prepare','boot',*OPS))
    p.add_argument('directory',type=Path)
    p.add_argument('generation',type=int,nargs='?')
    p.add_argument('--sectors',type=int,default=base.ODD)
    p.add_argument('--name')
    p.add_argument('--to')
    p.add_argument('--file',type=Path)
    p.add_argument('--pages',type=int)
    p.add_argument('--record',type=int)
    p.add_argument('--desktop-gen',type=int)
    a=p.parse_args()
    root=a.directory.absolute()
    if root.resolve()!=root or ',' in str(root):p.error('use a direct path without commas')
    if (a.action in ['prepare','boot'])!=(a.generation is None):p.error('supply generation for filesystem commands')
    if a.action in ('get','put') and not a.file:p.error('file required')
    if a.action=='grow' and not a.pages:p.error('pages required')
    with platform('tcg'),lab.profile():
        if a.action=='prepare':return prepare(root,a.sectors)
        with regular(root/MANIFEST).open() as manifest:
            fcntl.flock(manifest,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with lab.Service() as srv:owner(Owner(root,json.load(manifest),srv),a)

if __name__=='__main__':main()
