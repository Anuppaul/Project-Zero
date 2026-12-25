"""Literal native x86-64 patch orchestration and exact pinned raw SHA-256 reuse."""
import sys,hashlib,json,tarfile
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r24a'))
from byte_layout import Image,elf,imm,emit
PIN='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
def crypto():
 archive=R.parent/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
 with tarfile.open(archive,'r:gz') as t:b=t.extractfile('lib/sha256.bin').read()
 assert len(b)==965 and hashlib.sha256(b).hexdigest()==PIN
 return b
def layout():
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);jb=lambda s:j('0f82',s);ja=lambda s:j('0f87',s);jbe=lambda s:j('0f86',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 h('48833c2401');nz('usage')
 # 0x210000 input area, then 1 MiB output, anonymous RW. Hash scratch on stack.
 h('4883ec60 31ff be00003100 ba03000000 41ba22000000 49c7c0ffffffff 4531c9');sc(9);h('4885c0');j('0f88','io')
 h('4989c4 4989c6 4d8dbc2401202000')
 L('read');h('4c89fa 4c29f2');z('bad');h('31ff 4c89f6');sc(0);h('4883f8fc');z('read');h('4885c0');j('0f88','io');z('read.done');h('4901c6');go('read')
 L('read.done');h('4d89f7 4c89f0 4c29e0 4883f858');jb('bad')
 h('41813c24505a5041');nz('bad');h('41817c240454303100');nz('bad');h('41837c241400');nz('bad')
 h('418b442408 85c0');z('bad');h('3d00001000');ja('bad')
 h('418b54240c 85d2');z('bad');h('81fa00001000');ja('bad')
 h('418b4c2410 85c9');z('bad');h('81f900010000');ja('bad')
 h('c1e104 83c158 4d8d2c0c 4d8d740500 4d39fe');ja('bad')
 # Hash entire original; scratch returned digest on stack. Callee saves r12..r15.
 h('4c89ef 418b742408 4889e2');call('sha256');h('85c0');nz('io')
 h('4889e7 498d742418 b920000000 fc f3a6');nz('before.bad')
 h('498d9c2400002100 498d6c2458 4531c0 4531c9 458b542410 41bbffffffff')
 L('edit');h('4585d2');z('tail')
 h('837d0c00');nz('bad');h('8b4500 413b442408');ja('bad')
 h('4183fbff');z('first');h('4439d8');jbe('bad')
 L('first');h('4439c0');jb('bad');h('4189c3 8b4d04 8b5508')
 h('418b7c2408 29c7 39f9');ja('bad')
 h('89cf 09d7');z('bad');h('413b54240c');ja('bad')
 h('8d3c08 897c2420 4429c0')
 # gap copy.
 h('4b8d740500 4a8d3c0b 4101c1 453b4c240c');ja('bad')
 h('89c1 f3a4')
 # replacement pointer bound, output bound; rep copy then update.
 h('498d0416 4c39f8');ja('bad');h('4101d1 453b4c240c');ja('bad')
 h('4c89f6 89d1 f3a4 4989c6 448b442420 4883c510 41ffca');go('edit')
 L('tail');h('4d39fe');nz('bad');h('418b4c2408 4429c1 4101c9 453b4c240c');nz('bad')
 h('4b8d740500 4889df 418b44240c 29c8 4801c7 f3a4')
 # Check after digest before any stdout.
 h('4889df 418b74240c 4889e2');call('sha256');h('85c0');nz('io')
 h('4889e7 498d742438 b920000000 fc f3a6');nz('after.bad')
 h('4989de 458b7c240c')
 L('write');h('4d85ff');z('ok');h('bf01000000 4c89f6 4c89fa');sc(1);h('4883f8fc');z('write');h('4885c0');j('0f8e','io');h('4901c6 4929c7');go('write')
 L('ok');h('31ff');go('exit')
 L('usage');h('bf01000000');go('exit')
 L('bad');h('bf02000000');go('exit')
 L('io');h('bf03000000');go('exit')
 L('before.bad');h('bf04000000');go('exit')
 L('after.bad');h('bf05000000')
 L('exit');sc(60);h('0f0b')
 L('sha256');a.b.extend(crypto())
 return elf(a.finish())
if __name__=='__main__':emit(sys.argv[1],layout())
