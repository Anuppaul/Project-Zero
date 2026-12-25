"""External strict bounded reference CLI; not part of native runtime."""
import sys,struct,zlib
CAP=4*1024*1024
data=sys.stdin.buffer.read(CAP+1)
if not 18<=len(data)<=CAP or data[:4]!=b'\x1f\x8b\x08\x00':sys.exit(1)
try:
 z=zlib.decompressobj(-15);out=z.decompress(data[10:-8],CAP+1)
 if len(out)>CAP or not z.eof or z.unused_data or z.unconsumed_tail:sys.exit(1)
 if data[-8:]!=struct.pack('<II',zlib.crc32(out)&0xffffffff,len(out)):sys.exit(1)
except zlib.error:sys.exit(1)
sys.stdout.buffer.write(out)
