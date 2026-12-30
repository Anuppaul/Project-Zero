"""External GPT + FAT32 byte layout for removable UEFI file, not an OS runtime."""
from pathlib import Path
import struct,uuid,zlib,gzip,sys
S=512;N=131072;FIRST=2048;LAST=N-34
ESP=uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b')
DISK=uuid.UUID('505a4f53-0031-4001-8000-000000000001')
PART=uuid.UUID('505a4f53-0031-4001-8000-000000000002')
def crc(b):return zlib.crc32(b)&0xffffffff
def make(efi):
 assert 0<len(efi)<=2*1024*1024
 disk=bytearray(N*S);m=memoryview(disk)
 struct.pack_into('<B3sB3sII',m,446,0,b'\x00\x02\x00',0xee,b'\xff\xff\xff',1,N-1);m[510:512]=b'\x55\xaa'
 entries=bytearray(128*128)
 struct.pack_into('<16s16sQQQ',entries,0,ESP.bytes_le,PART.bytes_le,FIRST,LAST,0)
 name='Project Zero EFI'.encode('utf-16-le');entries[56:56+len(name)]=name
 for loc in (2,N-33):m[loc*S:loc*S+len(entries)]=entries
 def header(me,other,entry_lba):
  b=bytearray(S);struct.pack_into('<8sIIIIQQQQ16sQIII',b,0,b'EFI PART',0x10000,92,0,0,me,other,34,N-34,DISK.bytes_le,entry_lba,128,128,crc(entries))
  struct.pack_into('<I',b,16,crc(b[:92]));m[me*S:(me+1)*S]=b
 header(1,N-1,2);header(N-1,1,N-33)
 total=LAST-FIRST+1;reserved=32;fat=1
 while fat*128<total-reserved-2*fat+2:fat+=1
 clusters=total-reserved-2*fat;assert clusters>=65525
 boot=bytearray(S);boot[:3]=bytes.fromhex('eb5890');boot[3:11]=b'PZOS31J '
 struct.pack_into('<HBHBHHBHHHII',boot,11,S,1,reserved,2,0,0,0xf8,0,63,255,FIRST,total)
 struct.pack_into('<IHHIHH',boot,36,fat,0,0,2,1,6)
 boot[64:67]=bytes.fromhex('800029');struct.pack_into('<I',boot,67,0x50315a3a)
 boot[71:82]=b'PZOS31J    ';boot[82:90]=b'FAT32   ';boot[90:92]=b'\xeb\xfe';boot[510:512]=b'\x55\xaa'
 for off in (0,6):m[(FIRST+off)*S:(FIRST+off+1)*S]=boot
 chunks=(len(efi)+S-1)//S;used=3+chunks
 fs=bytearray(S);struct.pack_into('<I',fs,0,0x41615252);struct.pack_into('<III',fs,484,0x61417272,clusters-used,5+chunks);struct.pack_into('<I',fs,508,0xaa550000)
 for off in (1,7):m[(FIRST+off)*S:(FIRST+off+1)*S]=fs
 table=bytearray(fat*S);struct.pack_into('<5I',table,0,0x0ffffff8,0xffffffff,0x0fffffff,0x0fffffff,0x0fffffff)
 for i in range(chunks):struct.pack_into('<I',table,(5+i)*4,6+i if i+1<chunks else 0x0fffffff)
 for i in (0,1):
  off=(FIRST+reserved+i*fat)*S;m[off:off+len(table)]=table
 start=FIRST+reserved+2*fat
 def entry(name,attr,cluster,size=0):
  assert len(name)==11
  e=bytearray(32);e[:11]=name;e[11]=attr
  struct.pack_into('<H',e,16,0x21);struct.pack_into('<H',e,18,0x21);struct.pack_into('<H',e,20,cluster>>16);struct.pack_into('<H',e,24,0x21);struct.pack_into('<H',e,26,cluster&0xffff);struct.pack_into('<I',e,28,size);return e
 def cluster(c,b):
  assert len(b)<=S;off=(start+c-2)*S;m[off:off+len(b)]=b
 cluster(2,entry(b'PZOS31J    ',8,0)+entry(b'EFI        ',0x10,3))
 cluster(3,entry(b'.          ',0x10,3)+entry(b'..         ',0x10,0)+entry(b'BOOT       ',0x10,4))
 cluster(4,entry(b'.          ',0x10,4)+entry(b'..         ',0x10,3)+entry(b'BOOTX64 EFI',0x20,5,len(efi)))
 for i in range(chunks):cluster(5+i,efi[i*S:(i+1)*S])
 return disk
if __name__=='__main__':
 data=make(Path(sys.argv[1]).read_bytes())
 with Path(sys.argv[2]).open('wb') as f:
  with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as g:g.write(data)
