"""Independent format oracle and malformed-input testing; no native generation."""
import os,random,struct,subprocess as sp,threading,zlib
from pathlib import Path
root=Path(__file__).resolve().parent
magic=b'PZRF\x01\x00\x00\x00'
def frame(seq,data):
    return struct.pack('<IIQ',len(data),zlib.crc32(data),seq)+data
def encode(data):
    chunks=[data[i:i+16384] for i in range(0,len(data),16384)]
    return magic+b''.join(frame(i,x) for i,x in enumerate(chunks))+frame(len(chunks),b'')
def valid_prefix(blob):
    if blob[:8]!=magic:return b''
    pos=8;seq=0;out=bytearray()
    while pos+16<=len(blob):
        size,crc,index=struct.unpack_from('<IIQ',blob,pos);pos+=16
        if index!=seq or size>16384 or size==0 or pos+size>len(blob):break
        block=blob[pos:pos+size]
        if zlib.crc32(block)!=crc:break
        out+=block;pos+=size;seq+=1
    return bytes(out)
def run(app,data,args=()):
    return sp.run([root/app,*args],input=data,capture_output=True,timeout=5)
def check(app,data,output=b'',status=0):
    p=run(app,data)
    assert (p.returncode,p.stdout,p.stderr)==(status,output,b''),(app,len(data),p)
def main():
    for app in ('pack','unpack','verify','abi'):
        assert sp.check_output(['bash',root/'build.sh',app])==(root/app).read_bytes()
    rng=random.Random(2110)
    samples=[b'',b'abc',bytes(range(256)),b'a'*65537,b'\0'*32769]
    samples += [rng.randbytes(n) for n in (1,7,8,15,16,17,16383,16384,16385,32767,32768,32769,65536,65537,1048576)]
    samples += [rng.randbytes(rng.randrange(1,100000)) for _ in range(100)]
    for data in samples:
        enc=encode(data)
        check('pack',data,enc);check('unpack',enc,data);check('verify',enc)
    print(len(samples)*3,'format oracle cases PASS')
    # Every truncation of a short two-frame stream, trailing data and corrupt metadata.
    data=magic+frame(0,b'abc')+frame(1,b'\x00\xff')+frame(2,b'')
    check('unpack',data,b'abc\x00\xff');check('verify',data)
    bad=[data[:i] for i in range(len(data))]
    bad += [data+b'x',data+data,magic+struct.pack('<IIQ',16385,0,0),magic+frame(1,b'abc')+frame(2,b''),
            magic+frame(0,b'abc')+frame(0,b'xyz')+frame(1,b''),magic+struct.pack('<IIQ',0,1,0),
            magic+frame(0,b'abc')+frame(2,b''),magic+frame(0,b'abc')+frame(1,b'xyz')]
    # Change each single byte of a complete stream; magic, length, checksum, sequence or payload must fail.
    bad += [data[:i]+bytes([data[i]^0x80])+data[i+1:] for i in range(len(data))]
    for x in bad:
        check('verify',x,status=1)
        p=run('unpack',x)
        assert p.returncode==1 and p.stdout==valid_prefix(x),(len(x),p)
    print(len(bad)*2,'negative parser cases PASS; no corrupt frame emitted')
    assert run('abi',data).returncode==0
    # Fragmented pipe source produces the identical canonical record stream.
    for app,source,expected in [('pack',samples[-1],encode(samples[-1])),('unpack',encode(samples[-1]),samples[-1]),('verify',encode(samples[-1]),b'')]:
        p=sp.Popen([root/app],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
        def writer():
            with p.stdin as f:
                for i in range(0,len(source),37):
                    f.write(source[i:i+37]);f.flush()
        t=threading.Thread(target=writer);t.start()
        out=p.stdout.read();err=p.stderr.read();t.join();p.wait(timeout=5)
        assert (p.returncode,out,err)==(0,expected,b'')
    print('3 fragmented pipe and ABI register / callback rejection checks PASS')
    for app in ('pack','unpack','verify'):
        assert run(app,b'abc',('unexpected',)).returncode==1
        fd=os.open(root,os.O_RDONLY)
        try:
            p=sp.run([root/app],stdin=fd,capture_output=True,timeout=5)
            assert p.returncode==1
        finally:os.close(fd)
    for app,source in [('pack',b'a'),('unpack',encode(b'a'))]:
        with open('/dev/full','wb') as f:
            p=sp.run([root/app],input=source,stdout=f,stderr=sp.PIPE,timeout=5)
            assert p.returncode==1
    print('8 CLI and I/O failure cases PASS')
if __name__=='__main__':main()
