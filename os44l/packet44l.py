"""Compare the native extent decoder with the signed bytes and boundary vectors."""
from extent44l import *
import ctypes as ct
import mmap,random,hashlib
from application44l import program
from sign44l import release,NAME

def check():
    a=Bytes()
    decoder(a)
    code=a.finish()
    arena=mmap.mmap(-1,4096,prot=3)
    arena.write(code)
    ptr=ct.addressof(ct.c_char.from_buffer(arena))
    assert ct.CDLL(None).mprotect(ct.c_void_p(ptr),4096,5)==0
    fn=ct.CFUNCTYPE(ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_uint,ct.c_uint)(ptr)
    def decode(stream,goal,expected=None):
        dst=ct.create_string_buffer(b'Z'*(goal+32))
        status=fn(ct.addressof(dst)+16,stream,goal,len(stream))
        assert dst.raw[:16]==b'Z'*16 and dst.raw[16+goal:-1]==b'Z'*16
        if expected is None:
            assert status==-1
        else:
            assert status==0 and dst.raw[16:16+goal]==expected
    raw=program()
    pkg=release()[1][NAME]
    data=packet(raw)
    assert data==pkg[256:256+len(data)] and raw==unpack(pkg)
    decode(data[12:],len(raw),raw)
    main=len(raw[:SPLIT].rstrip(b'\xcc'))
    count=main+len(raw)-SPLIT
    assert count>SPLIT
    print('PASS native decoder matches signed image',len(raw),'bytes including',SPLIT-main,'alignment bytes,',count,'excluding alignment')
    print('Expanded SHA256',hashlib.sha256(raw).hexdigest())
    print('Native decoder',len(code),'bytes, packed record',len(data))
    for n in (SPLIT+1,17*4096,18*4096+13,19*4096,20*4096,21*4096,22*4096,LIMIT):
        r=random.Random(n)
        buf=r.randbytes(8192)
        payload=(buf*12)[:n]
        encoded=packet(payload)
        decode(encoded[12:],n,payload)
        decode(encoded[12:],n-1)
        decode(encoded[12:],n+1)
        decode(encoded[12:-1],n)
    print('PASS eight expansion sizes through 23 pages and 24 length or truncation refusals')
    for src,n in [(b'',1),(b'\x80',4),(b'\x80\0\0',3),(b'\x80\1\0',3),
                  (b'\x7fX',128),(b'\0X\x80\2\0',4),(b'\0X\xff\1\0',130)]:
        decode(src,n)
    for src in [bytes(SPLIT),bytes(LIMIT+1),random.Random(88).randbytes(LIMIT)]:
        try:packet(src)
        except ValueError:pass
        else:raise AssertionError('capacity')
    print('PASS seven bad tokens and three package boundary refusals')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
