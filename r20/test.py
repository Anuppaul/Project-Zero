"""External independent oracles and boundary/error tests."""
import os,random,re,subprocess as sp,sys,zlib
from pathlib import Path
root=Path(__file__).resolve().parent
rng=random.Random(2041)
def oracle(data):
    words=len(re.findall(rb"[^\x09-\x0d\x20]+",data))
    return (f'{zlib.crc32(data):08x}\n'.encode(),
            f'{len(data)} {data.count(bytes([10]))} {words}\n'.encode())
def test(apps):
    samples=[b'',b'123456789',b'\x00',b'\x09\x0a\x0b\x0c\x0d ',bytes(range(256)),b'hello\nworld',b'a'*16383+b' b\n',b' '*16383+b'xx xx',b'a'*65537]
    for n in [1,7,255,1023,16383,16384,16385,32767,32768,32769,65536,262149]:
        samples.append(rng.randbytes(n))
    for _ in range(60):
        samples.append(rng.randbytes(rng.randrange(0,75000)))
    for data in samples:
        for app,expected in zip(apps,oracle(data)):
            p=sp.run([app],input=data,capture_output=True,timeout=5)
            assert (p.returncode,p.stdout,p.stderr)==(0,expected,b''),(app,len(data),p.returncode)
    for app in apps:
        p=sp.run([app,'unexpected'],input=b'abc',capture_output=True)
        assert p.returncode==1 and not p.stdout
        fd=os.open(root,os.O_RDONLY)
        try:
            p=sp.run([app],stdin=fd,capture_output=True)
            assert p.returncode==1 and not p.stdout
        finally:
            os.close(fd)
        with open('/dev/full','wb') as fail:
            p=sp.run([app],input=b'abc',stdout=fail,stderr=sp.PIPE)
            assert p.returncode==1
    print(f'{len(samples)*2} oracle comparisons + 6 error cases PASS')
if __name__=='__main__':
    test([root/'crc',root/'stats'] if len(sys.argv)==1 else list(map(Path,sys.argv[1:])))
    if len(sys.argv)==1:
        assert sp.run([root/'abi'],input=b'x').returncode==0
        assert sp.run([root/'abi'],input=b'').returncode==1
        print('Native split-buffer ABI fixture, invalid FD, callback rejection, callee-saved registers PASS')
