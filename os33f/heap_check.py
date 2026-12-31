"""Separate disposable authority for two literal Ring 3 heap stress programs."""
from lifecycle_check import m
from pathlib import Path
from layout import ALPHA
import struct,json,tempfile,sys
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
import fixtures
FILE=Path(__file__).with_name('heap.json')
def program(fail):
    raw=bytearray(32)
    def h(code):raw.extend(bytes.fromhex(code))
    def resize(n,result):
        h(f'6a{n:02x}5b 6a2f58 cd80 4883f8{result&255:02x} 74020f0b')
    h('48bf0010000080000000 488b4f10 488b17 48be0080010080000000 bd20000000')
    again=len(raw)
    resize(1,0);h('48833e00 74020f0b 48c70644332211')
    resize(7,-12 if fail else 0)
    if not fail:h('80beff6f000000 74020f0b c686ff6f00007a')
    h('48813e44332211 74020f0b')
    resize(0,0)
    h('ffcd 7500');assert len(raw)-again<128;raw[-1]=(again-len(raw))&255
    resize(2,0)
    h('48833e00 74020f0b 48c70644332211 c78600100000'+struct.pack('<I',ALPHA).hex())
    original=fixtures.package(ALPHA,1,5,1)
    raw.extend(original[original.index(bytes.fromhex('48bf0040010080000000')):65792])
    assert len(raw)<4096
    hdr=bytearray(original[:256]);struct.pack_into('<I',hdr,20,len(raw))
    return bytes(hdr)+raw.ljust(65536,bytes(1))+original[65792:]
base_messages=fixtures.messages
def messages(keys):
    policy=base_messages(keys)['keys0001']
    return {'keys0001':policy,'heaploop':(1,program(False)),'heapfail':(1,program(True))}
def main():
    if '--create' in sys.argv:
        with m.patch.object(fixtures,'messages',messages),m.patch.object(fixtures,'FILE',FILE):
            fixtures.create()
        return
    raw=json.loads(FILE.read_text());keys=list(map(bytes.fromhex,raw['keys']))
    ps={}
    for name,(idx,msg) in messages(keys).items():
        sig=bytes.fromhex(raw['signatures'][name])
        rsa.RSAPublicNumbers(65537,int.from_bytes(keys[idx],'little')).public_key().verify(sig[::-1],msg,padding.PKCS1v15(),hashes.SHA256())
        ps[name]=msg+sig
    for mode,case in [('heap_limit','heapfail'),('churn','heaploop')]:
        with tempfile.TemporaryDirectory() as state:
            mod=keys[0];assert m.nv(state,mod)==m.genesis(mod)
            out=m.run(mod,ps,m.medium(mode,ps),mode,{2:case},state)
            gen,cat=m.snapshot(out)
            assert gen==2 and m.nv(state)==m.sha(cat[16:48]+m.sha(cat))
if __name__=='__main__':main()
