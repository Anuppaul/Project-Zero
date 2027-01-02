"""Compare the native extent decoder with the signed bytes and boundary vectors."""
from extent44ae5 import *
import ctypes as ct
import mmap,random,hashlib
from application44ae5 import program
from sign44ae5 import release,NAME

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
    data=packet(raw[SPLIT:])
    assert data==pkg[HEAD:] and raw==unpack(pkg)
    decode(data[12:],len(raw)-SPLIT,raw[SPLIT:])
    main=len(raw[:SPLIT].rstrip(b'\xcc'))
    count=main+len(raw)-SPLIT
    assert count>SPLIT
    print('PASS native decoder matches signed image',len(raw),'bytes including',SPLIT-main,'alignment bytes,',count,'excluding alignment')
    print('Expanded SHA256',hashlib.sha256(raw).hexdigest())
    print('Native decoder',len(code),'bytes, packed record',len(data))
    for n in (1,4096,8193,16384,32768,65536,94209,LIMIT-SPLIT):
        r=random.Random(n)
        buf=r.randbytes(8192)
        payload=(buf*32)[:n]
        encoded=packet(payload)
        decode(encoded[12:],n,payload)
        decode(encoded[12:],n-1)
        decode(encoded[12:],n+1)
        decode(encoded[12:-1],n)
    print('PASS eight expansion sizes through 62 tail pages and 24 length or truncation refusals')
    for src,n in [(b'',1),(b'\x80',4),(b'\x80\0\0',3),(b'\x80\1\0',3),
                  (b'\x7fX',128),(b'\0X\x80\2\0',4),(b'\0X\xff\1\0',130)]:
        decode(src,n)
    for src in [bytes(),bytes(LIMIT-SPLIT+1)]:
        try:packet(src)
        except ValueError:pass
        else:raise AssertionError('capacity')
    print('PASS seven bad tokens and two package boundary refusals')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
