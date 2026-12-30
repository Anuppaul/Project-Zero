"""Firmware ABI bridge to native record-plane admission; literal x86-64 only."""
from pathlib import Path
import sys,struct
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image,imm
from dispatch import body as dispatcher
HERE=Path(__file__).resolve().parent
def body(memory,auth,sched):
 d,labels=dispatcher(auth,sched)
 a=Image();h,L,j=a.h,a.label,a.rel
 def cc(op,lab='compromised'):j('0f'+op,lab)
 # Microsoft x64 entry bridge; preserve nonvolatile rdi/rsi as well.
 h('53 57 56 4154 4155 4156 4157 4881ec00050000 4989cc 4989d5 4d89c6 4d89cf')
 h('4d85e4');cc('84');h('4c89e0 4883c060');cc('82')
 h('48b8505a424f4f543031 49390424');cc('85')
 h('41837c240801');cc('85');h('41837c240c60');cc('85')
 h('4d396c2420');cc('85');h('4d39742428');cc('85');h('4d397c2438');cc('85')
 h('41837c244001');cc('85');h('49837c244800');cc('85')
 for i in (16,24,80):
  h('49837c24'+f'{i:02x}'+'00');cc('84')
 h('498b442458 4883f807');cc('87');h('83e005 83f805');cc('85')
 # Native map summary; local 64-byte output.
 h('4c89ef 4c89f6 4c89fa 4889e1 41b840000000 41b901000000')
 j('e8','memory');h('4885c0');cc('85')
 h('8b44240c 413b442444');cc('85')
 # Private initial event queue, 1056 bytes at rsp+0x40. No global writes.
 h('488d7c2440 31c0 b984000000 f348ab')
 h('48b8505a4f5351303031 4889442440 c744244820000000 48c744245001000000')
 def enqueue(label,status):
  j('488d3d','grants');h('be60000000 488d542440 b920040000')
  j('4c8d05',label);h('41b930000000');j('e8','dispatch')
  h('4883f8'+f'{status&255:02x}');cc('85','aborted')
 for label,status in [('req10',0),('req20',0),('req30',0),('denied',-13),('stale',-116),('req20',-17)]:
  enqueue(label,status)
 # Read actual scheduled records by privileged take. Check full selected record.
 for tick,ident,ready,prio,seq in [(2,30,2,0,3),(2,20,2,1,2),(5,10,5,3,1)]:
  h('488d7c2440 be20040000 ba02000000 b9'+imm(tick)+' 4531c0 4c8d8c2460040000');j('e8','scheduler');h('4885c0');cc('85','aborted')
  for off,val in [(0x460,ident),(0x468,ready),(0x470,prio),(0x478,seq)]:
   h('4883bc24'+imm(off)+f'{val:02x}');cc('85','aborted')
 h('488d7c2440 be20040000 ba02000000 b905000000 4531c0 4c8d8c2460040000');j('e8','scheduler');h('4883f8fe');cc('85','aborted')
 h('488d7c2440 be20040000 31d2 31c9 4531c0 4531c9');j('e8','scheduler');h('4885c0');cc('85','aborted')
 h('837c244c00');cc('85','aborted');h('48837c245004');cc('85','aborted')
 h('31c0');j('e9','done')
 L('compromised');h('48b82100000000000080');j('e9','done')
 L('aborted');h('48b81500000000000080')
 L('done');h('4881c400050000 415f 415e 415d 415c 5e 5f 5b c3')
 while len(a.b)%16:h('90')
 L('memory');a.b.extend(memory)
 while len(a.b)%16:h('90')
 L('dispatch');a.labels['scheduler']=len(a.b)+labels['scheduler'];a.b.extend(d)
 while len(a.b)%16:h('90')
 L('grants');a.b.extend(struct.pack('<8sIIQQ',b'PZAUTH01',1,2,1,0))
 for subject,rights in [(1,8),(2,1)]:a.b.extend(struct.pack('<QQIIQ',subject,1,rights,0,0))
 for label,subject,gen,ident,ready,priority in [('req10',1,1,10,5,3),('req20',1,1,20,2,1),('req30',1,1,30,2,0),('denied',2,1,99,0,0),('stale',1,2,98,0,0)]:
  L(label);a.b.extend(struct.pack('<5QII',subject,1,gen,ident,ready,priority,0))
 return a.finish()
if __name__=='__main__':
 Path(sys.argv[1]).write_bytes(body(*[(HERE/n).read_bytes() for n in ('memory.bin','authority.bin','schedule.bin')]))
