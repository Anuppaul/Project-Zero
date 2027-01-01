"""External signing fixture and independent full-disk observer for Q35."""
import native43h as code
import lab43g as base
from lab43g import lab,platform,Path,sec,tempfile,sha,ticket,hardware,patch,contextlib,subprocess,time
from boot43g import maintenance
import os,struct,zlib,hashlib
from dataclasses import dataclass
from functools import lru_cache

S=512
ODD=196613
FULL=base.FULL
TOTAL=base.TOTAL

def receipts(m):
    return [s[6:].decode() for s in lab.serial(m.path).splitlines() if s.startswith(b'PZ43H:')]

def blocks(sectors):
    return [('stage',100000,1),*((k,sectors-33 if k=='rear' else at,n) for k,at,n in code.g.PLAN),
            ('publish',100000,1)]

def headers(sectors,primary,pair):
    # Independent host oracle. The EFI program sees only its signed templates
    # for a 64 MiB disk and the actual EFI_BLOCK_IO_MEDIA value.
    seed=code.g.media.make(primary,True)
    entries=bytes(seed[1024:17408])
    guid=seed[568:584]
    def header(here,other,table):
        b=bytearray(512)
        struct.pack_into('<8sIIIIQQQQ16sQIII',b,0,b'EFI PART',65536,92,0,0,here,other,34,
                         sectors-34,guid,table,128,128,zlib.crc32(entries))
        struct.pack_into('<I',b,16,zlib.crc32(b[:92]))
        return bytes(b)
    pmbr=bytearray(seed[:512])
    struct.pack_into('<I',pmbr,458,min(sectors-1,0xffffffff))
    return dict(pmbr=bytes(pmbr),front=header(1,sectors-1,2)+entries,
                rear=entries+header(sectors-1,1,sectors-33),
                publish=(b'PZLIVE43'+struct.pack('<Q',sectors-1)+pair).ljust(512,b'\0'))

def verify_gpt(path,sectors):
    assert path.stat().st_size==sectors*S
    with path.open('rb') as f:
        def read(at,n=1):
            f.seek(at*S)
            data=f.read(n*S)
            assert len(data)==n*S
            return data
        a,b=read(1),read(sectors-1)
        assert read(0)[450]==238 and struct.unpack_from('<II',read(0),454)==(1,min(sectors-1,0xffffffff))
        assert read(0)[510:]==b'\x55\xaa'
        assert a[56:72]==b[56:72] and a[56:72]!=bytes(16)
        entries=read(2,32)
        assert entries==read(sectors-33,32)
        assert struct.unpack_from('<QQ',entries,32)==(2048,99999)
        assert struct.unpack_from('<QQ',entries,160)==(100000,112303) and not any(entries[256:])
        crcs=[]
        for buf,here,other,table in [(a,1,sectors-1,2),(b,sectors-1,1,sectors-33)]:
            assert buf[:8]==b'EFI PART' and struct.unpack_from('<II',buf,8)==(65536,92)
            assert struct.unpack_from('<4Q',buf,24)==(here,other,34,sectors-34)
            assert struct.unpack_from('<QIII',buf,72)==(table,128,128,zlib.crc32(entries))
            crc=zlib.crc32(buf[:16]+bytes(4)+buf[20:92])
            assert struct.unpack_from('<I',buf,16)[0]==crc
            crcs.append(crc)
        assert read(100000)[:16]==b'PZLIVE43'+struct.pack('<Q',sectors-1)
        print('GPT',sectors,sectors-33,sectors-1,*crcs,zlib.crc32(entries),flush=True)

@dataclass
class Expected:
    sectors:int
    extents:dict
    def chunks(self):
        cursor=0
        zero=bytes(1<<20)
        for lba,data in [*sorted(self.extents.items()),(self.sectors,b'')]:
            assert cursor<=lba and len(data)%512==0
            while cursor<lba:
                n=min(2048,lba-cursor)
                yield zero[:n*512]
                cursor+=n
            if data:yield data
            cursor+=len(data)//512
    def check(self,path):
        digest=hashlib.sha256()
        with path.open('rb') as f:
            for buf in self.chunks():
                assert f.read(len(buf))==buf,('disk differs at or before byte',f.tell())
                digest.update(buf)
            assert f.read(1)==b'' and f.tell()==self.sectors*512
        return digest.hexdigest()

def expect(m,n=11):
    pieces={}
    for name,lba,count in blocks(m.sectors)[:n]:
        data=m.sources[name]
        assert len(data)==count*512
        pieces[lba]=data
    return Expected(m.sectors,pieces)

class Machine(base.Machine):
    def bind_size(self,sectors,eui):
        self.sectors=code.capacity(sectors)
        self.eui=eui
        self.info=code.policy(self.pair,self.pin,self.primary,self.catalog,eui,sectors)
        self.sources=headers(sectors,self.primary,self.pair)
        self.sources.update(stage=self.info['pending'],bank=self.first)
        for name,at,count in blocks(sectors):
            if name not in self.sources:self.sources[name]=bytes(self.original[512*at:512*(at+count)])
        self.original=expect(self)
        print('PROFILE',sectors,eui,self.pair.hex(),self.pin.hex(),sha(self.primary),
              self.anchor.hex(),self.catalog.hex(),sha(self.copy),self.spare,flush=True)
        print('POLICY',*[self.info[n].hex() for n in ('grant','ready','bound','spent')],flush=True)
    def blank(self,sectors=None):
        n=self.sectors if sectors is None else sectors
        with self.disk.open('wb') as out:out.truncate(n*512)
        print('BLANK',n,Expected(n,{}).check(self.disk),flush=True)
    def audit(self,expected,archive=None):
        digest=expected.check(self.disk)
        if expected is self.original:verify_gpt(self.disk,self.sectors)
        assert self.archive.read_bytes()==(self.copy if archive is None else archive)
        assert sha((self.path/'spare.img').read_bytes())==self.spare
        assert lab.enroll(self.state)==self.anchor and lab.m.nv(self.state)==self.catalog
        print('AUDIT',digest,sha(self.archive.read_bytes()),self.anchor.hex(),self.catalog.hex(),flush=True)
    def run(self,expected,events,spare=True,launch=False):
        with maintenance(),patch.object(base,'receipts',receipts):
            result=super().run(expected,events,spare,launch)
        print('NV spent',self.info['spent'].hex(),flush=True)
        return result

@contextlib.contextmanager
def fixture(path,sectors=ODD,authorize=True):
    mod,ps=lab.packages()
    eui=0x5254000000000000|int.from_bytes(os.urandom(5),'big')
    with lab.Service() as srv:
        with tempfile.TemporaryDirectory() as td:
            t=Path(td)
            _,key,cert=sec.keypair(t)
            variables=sec.enrolled(t,cert)
            signed=[]
            def sign(data):
                (t/'out.efi').unlink(missing_ok=True)
                signed.append(sec.sign_pe(data,t,key,cert))
                subprocess.run([str(sec.TOOLS/'sbverify'),'--cert',str(cert),str(t/'out.efi')],
                               check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                return signed[-1]
            with code.geometry(sectors):raw,img,_=lab.init(path,1,mod,ps,srv,sign)
            primary=signed[1]
            pair=(path/'release.img').read_bytes()[51200016:51200032]
            pin=lab.digest(lab.initial(img))
            body,_=code.selector(pair,pin,primary,lab.Oracle(raw).digest(),eui,sectors)
            spare=sign(body)
        assert not t.exists() and len(signed)==3
        (path/'vars.fd').write_bytes(variables)
        (path/'spare.img').write_bytes(code.g.media.make(spare))
        print('SIGNED',len(primary),sha(primary),len(spare),sha(spare),'key removed',flush=True)
        with code.geometry(sectors):m=Machine(path,1,ps,srv,raw,img,primary,pair,pin)
        m.bind_size(sectors,eui)
        if authorize:assert ticket(m.state,m.info['grant'])==m.info['ready']
        m.blank()
        yield m

def test(sectors):
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),sectors) as m:
        frame=m.run(TOTAL,FULL)
        assert m.run(0,['TRUSTED','SEALED','VERIFIED'])==frame
        assert m.run(0,[],False,True)==frame
        print('PASS independent NVMe cold boot',sectors,flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('sectors',type=int,nargs='?',default=ODD)
    test(code.capacity(p.parse_args().sectors))
