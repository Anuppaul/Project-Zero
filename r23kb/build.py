import struct, pathlib
P=pathlib.Path(__file__).parent
b=bytearray(); labels={}; fixes=[]
def h(s): b.extend(bytes.fromhex(s))
def L(s): assert s not in labels; labels[s]=len(b)
def j(op,s): h(op); fixes.append((len(b),s));h('00000000')
def imm(n): return struct.pack('<I',n).hex()
def fail(op='0f85'): j(op,'bad')
# Entry harness: read at most 513 bytes; EOF required. No runtime libraries.
h('4881ec10040000 4989e4 4531ed')
L('read');h('31c0 31ff 4b8d342c ba01020000 4c29ea 0f05 4883f8fc');j('0f84','read');h('4885c0');j('0f88','exitbad');j('0f84','eof');h('4901c5 4981fd01020000');j('0f83','exitbad');j('e9','read')
L('eof');h('4c89e6 4c89ea');j('e8','parse');h('4885c0');j('0f88','exitbad');h('4531f6')
L('write');h('4d39ee');j('0f84','ok');h('b801000000 bf01000000 4b8d3434 4c89ea 4c29f2 0f05 4883f8fc');j('0f84','write');h('4885c0');j('0f8e','exitbad');h('4901c6');j('e9','write')
L('ok');h('31ff');j('e9','exit');L('exitbad');h('bf01000000');L('exit');h('b83c000000 0f05 0f0b')
# parse(rsi=buffer,rdx=len): rax=gen or -1, rdx=current, rcx=previous or zero.
# All registers used by parser are caller-saved; input is never modified.
L('parse');h('4881fa00020000');fail('0f87');h('4989f0 4901d0');fail('0f82')
def literal(s,name):
    h('4c89c0 4829f0 483d'+imm(len(s)));fail('0f82');j('488d3d',name);h('b9'+imm(len(s))+' fc f3a6');fail()
literal(b'{"current":"','prefix');h('4989f1');j('e8','name');literal(b'","generation":','middle')
h('4c39c6');fail('0f83');h('803e30');fail('0f84');h('4531d2')
L('digit');h('4c39c6');fail('0f83');h('0fb606 83e830 83f809');j('0f87','digitsdone');h('4d6bd20a');fail('0f80');h('4901c2');fail('0f80');h('48ffc6');j('e9','digit')
L('digitsdone');h('4d85d2');fail('0f84');literal(b',"previous":','prev');h('4c39c6');fail('0f83');h('803e22');j('0f84','hasprev');literal(b'null','null');h('4531db');j('e9','tail')
L('hasprev');h('4983fa02');fail('0f82');h('48ffc6 4989f3');j('e8','name');literal(b'"','quote');h('56 4c89de 4c89cf b92a000000 fc f3a6 5e');fail('0f84')
L('tail');literal(b'}\n','tailstr');h('4c39c6');fail();h('4c89d0 4c89ca 4c89d9 c3')
# Name: check 42 bytes before reading; prefix and 32 lowercase hex.
L('name');h('4c89c0 4829f0 483d2a000000');fail('0f82');j('488d3d','nameprefix');h('b90a000000 fc f3a6');fail();h('b920000000')
L('hex');h('0fb606 83f830');fail('0f82');h('83f839');j('0f86','hexnext');h('83f861');fail('0f82');h('83f866');fail('0f87');L('hexnext');h('48ffc6 ffc9');j('0f85','hex');h('c3')
# Fail from name call must unwind its return address. Use separate bad target for name.
L('bad');h('48c7c0ffffffff c3')
# Name failure branches redirected to a dedicated unwind path.
L('namebad');h('4883c408');j('e9','bad')
for name,s in [('prefix',b'{"current":"'),('middle',b'","generation":'),('prev',b',"previous":'),('null',b'null'),('quote',b'"'),('tailstr',b'}\n'),('nameprefix',b'.pz-stage-')]:L(name);b.extend(s)
for p,s in fixes:
    if s=='bad' and labels['name']<=p<labels['bad']:s='namebad'
    struct.pack_into('<i',b,p,labels[s]-p-4)
size=176+len(b)
elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+b
p=P/'state-check';p.write_bytes(elf);p.chmod(0o755);(P/'state-check.hex').write_text(elf.hex()+'\n')
