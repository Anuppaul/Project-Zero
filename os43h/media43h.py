"""Prepare, recover and cold-boot a private Q35 deployment of a selected size."""
import argparse,fcntl,json,struct,shutil,os
from lab43h import (Path,Machine,code,lab,fixture,platform,receipts,tempfile,patch,
                    Expected,sha,time)
import media43g as prior

MANIFEST='lab43h.json'

def regular(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink!=1:
        raise ValueError('expected a regular private image')
    return path

def check(root,info):
    if root.stat().st_mode&0o077 or info['profile']!='R43-H':
        raise ValueError('expected private R43-H lab')
    tpm=root/'tpm'
    if tpm.is_symlink() or not tpm.is_dir() or not any(tpm.iterdir()):
        raise ValueError('missing private emulator state')
    for path in tpm.iterdir():regular(path)
    files={n:sha(regular(root/n).read_bytes()) for n in prior.FIXED}
    if info['immutable']!=files:raise ValueError('changed recovery media')
    if regular(root/'release.img').stat().st_size!=512*code.capacity(info['sectors']):
        raise ValueError('incorrect replacement size')
    regular(root/'vars.fd')
    if os.path.lexists(root/'serial.log'):regular(root/'serial.log')

def prepare(root,sectors):
    code.capacity(sectors)
    root.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory() as td,fixture(Path(td),sectors) as m:
        assert (m.path/'work.img').read_bytes()==m.raw
        for n in (*prior.FIXED,'vars.fd'):shutil.copyfile(m.path/n,root/n)
        shutil.copytree(m.path/'tpm',root/'tpm')
        with (root/'release.img').open('xb') as f:f.truncate(sectors*512)
        spare=(root/'spare.img').read_bytes()
        assert spare.count(m.primary)==1
        info=dict(profile='R43-H',sectors=sectors,eui=m.eui,grant=m.info['grant'].hex(),
                  primary_offset=spare.index(m.primary),primary_bytes=len(m.primary),
                  immutable={n:sha((m.path/n).read_bytes()) for n in prior.FIXED})
        check(root,info)
        (root/MANIFEST).write_text(json.dumps(info,indent=2,sort_keys=True)+'\n')
        print('PASS private replacement prepared',sectors,sha((root/MANIFEST).read_bytes()))

class Persistent(Machine):
    def __init__(self,root,srv,info):
        self.path,self.srv,self.n=root,srv,1
        self.disk=root/'release.img'
        self.archive=root/'rescue.img'
        self.state=str(root/'tpm')
        self.raw=(root/'work.img').read_bytes()
        self.copy=self.archive.read_bytes()
        self.first=lab.bank(self.copy,0)
        length=struct.unpack_from('<I',self.first,16)[0]
        assert lab.initial(self.first[512:512+length])==self.first
        self.pin=lab.digest(self.first)
        self.anchor=lab.anchor42(self.first)
        self.pair=self.copy[51200016:51200032]
        self.catalog=lab.Oracle(self.raw).digest()
        spare=(root/'spare.img').read_bytes()
        self.spare=sha(spare)
        pos=info['primary_offset']
        assert pos>0 and info['primary_bytes']==10248
        self.primary=spare[pos:pos+info['primary_bytes']]
        _,self.ps=lab.packages()
        # Observer-only FAT template. Never attach the comparison image.
        self.original=code.g.media.make(self.primary,True)
        self.bind_size(info['sectors'],info['eui'])
        if self.info['grant'].hex()!=info['grant']:raise ValueError('changed profile')

def run(root,action,sectors,timeout):
    if ',' in str(root) or root!=root.resolve():raise ValueError('use a direct path without commas')
    if action=='prepare':return prepare(root,sectors)
    path=regular(root/MANIFEST)
    with path.open() as manifest:
        fcntl.flock(manifest,fcntl.LOCK_EX|fcntl.LOCK_NB)
        info=json.load(manifest)
        check(root,info)
        boot=lab.boot
        def wait_for_entry(g,path,index):
            end=time.monotonic()+timeout
            while g.log.stat().st_size<32:
                if time.monotonic()>end or b'PZREL:FAIL' in lab.serial(path):
                    raise RuntimeError(('recovery stopped',lab.serial(path)[-320:]))
                time.sleep(.04)
            return boot(g,path,index)
        with lab.Service() as srv:
            m=Persistent(root,srv,info)
            if action=='recover':
                with patch.object(prior,'receipts',receipts),patch.object(lab,'boot',wait_for_entry):
                    prior.recover(m)
            else:
                m.audit_state('spent',m.original)
                m.run(0,[],False,True)
        check(root,info)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','recover','boot'))
    parser.add_argument('directory',type=Path)
    parser.add_argument('--sectors',type=int,help='exact 512-byte sector count, required for prepare')
    parser.add_argument('--timeout',type=int,default=180,help='seconds to wait for a resident recovery receipt')
    args=parser.parse_args()
    if (args.action=='prepare')!=(args.sectors is not None) or args.timeout<1:
        parser.error('supply --sectors only for prepare and use a positive timeout')
    with platform('tcg'),lab.profile():run(args.directory.absolute(),args.action,args.sectors,args.timeout)
