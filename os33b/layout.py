"""R33-B1 native signed admission for the deferred runtime slot."""
import importlib.util,sys,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(__file__).resolve().parent))
import signed_loader,manifest
spec=importlib.util.spec_from_file_location('r33a_layout',ROOT/'os33a/layout.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
k=a.k
def image(modulus,mode='cycle'):
    # Parent image emitter uses an adapter for boot-only mask and resident
    # lifecycle. Add crypto after services, with no package2 bytes in rodata.
    old_loader=a.b.persistent_loader.emit
    old_apps=k.apps.emit
    old_packages=a.packages
    class Rights:
        def __init__(self,inner):self.inner=inner;self.hits=[0,0,0]
        def __getattr__(self,n):return getattr(self.inner,n)
        def h(self,s):
            if s=='4c89e2 4869d2c0000000':
                # Trusted native loader receipt (status authenticated by
                # app_dispatch). No immutable slot2 package in the image.
                self.hits[0]+=1
                self.inner.h('4c89e2 48c1e205 498d8c1740a03800')
                return
            if s=='4801d1 8b5110 480fa3c2':self.hits[1]+=1;s='8b5108 480fa3c2'
            self.inner.h(s)
        def r(self,op,n):
            if op=='488d0d' and n=='app_package_0':self.hits[2]+=1;return
            self.inner.r(op,n)
    def services(out):
        wrapper=Rights(out);old_apps(wrapper);assert wrapper.hits==[1,1,1],wrapper.hits
        manifest.emit(out,modulus)
    def boot_packages(m):
        return old_packages(m)[:2]
    try:
        a.b.persistent_loader.emit=signed_loader.emit
        k.apps.emit=services
        a.packages=boot_packages
        return a.image(mode)
    finally:
        a.b.persistent_loader.emit=old_loader;k.apps.emit=old_apps;a.packages=old_packages
def package(identity=0x1001,version=2,rights=5, variant=0, fault=False):
    # A distinct literal code fixture, never embedded in resident EFI.
    # Exercises actual SDK UTF8 (empty string) and publish rights, plus
    # unauthorized sum denied for both identities. Self-capability separate.
    raw=bytearray();refs=[]
    def h(s):raw.extend(bytes.fromhex(s))
    def ck(n):h('4883f8'+f'{n&255:02x}'+'75');refs.append(len(raw));h('00')
    h('48bf0010000080000000 6878563412 31db')
    h('488b17 6a0259 6a2358 cd80');ck(0)
    h('31c9 31d2 6a2058 cd80');ck(0 if rights&1 else -13)
    h('31c9 31d2 6a2158 cd80');ck(-13)
    h('31c9 6a2a5a 6a2258 cd80');ck(0 if rights&4 else -13)
    h('48c74748'+struct.pack('<I',variant+100).hex())
    loop=len(raw);h('48ffc3 48ff4740 483b5f40 75');refs.append(len(raw));h('00');h('6a0158cd80');ck(0)
    if fault:h('48833f0175084883fb1872020f0b') # first generation only
    h('eb');raw.append((loop-len(raw)-1)&255)
    bad=len(raw);h('0f0b')
    for pos in refs:
        assert -128<=bad-pos-1<=127;raw[pos]=bad-pos-1
    assert 0<len(raw)<=160
    return struct.pack('<8s6I',b'PZAPP002',2,identity,rights,len(raw),version,0)+raw+bytes(160-len(raw))

if __name__=='__main__':
    import argparse,hashlib
    cli=argparse.ArgumentParser();cli.add_argument('--modulus',type=Path,required=True);cli.add_argument('--output',type=Path,required=True);cli.add_argument('--mode',choices=('cycle','reject','fault','no_launch'),default='cycle')
    args=cli.parse_args();raw,_=image(args.modulus.read_bytes(),args.mode)
    args.output.write_bytes(raw);print(len(raw),hashlib.sha256(raw).hexdigest())
