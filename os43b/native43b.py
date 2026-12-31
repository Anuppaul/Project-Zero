"""Literal x86-64 TCG2 counter admission. R14 Boot Services, R15 private state."""
import sys,struct,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31o'))
from tpm_probe import GUID,INDEX,Bytes,COMMANDS
import counter_io

FAMILY=bytes.fromhex('8001 00000016 0000017a 00000006 00000100 00000001')
NV_PUBLIC=bytes.fromhex('8001 0000000e 00000169')+struct.pack('>I',INDEX)
# SHA256 name algorithm, owner read/write, NV counter, NO_DA, WRITTEN, 8 bytes.
PUBLIC=struct.pack('>IHIHH',INDEX,11,0x22020012,0,8)
NAME=b'\x00\x0b'+hashlib.sha256(PUBLIC).digest()
EXPECTED=bytes.fromhex('8001 0000003e 00000000 000e')+PUBLIC+b'\x00\x22'+NAME
CAP_HEAD=bytes.fromhex('8001 0000001b 00000000')
CAP_TAIL=bytes.fromhex('00000006 00000001 00000100 322e3000')
PHASE=0x221210
BUFFER=0x221400

def guard(a):
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n).hex()
    def fail(cond='85'):j('0f'+cond,'guard_fail')
    def step(n):h('41c787'+d(PHASE)+d(n))
    def submit(name,packet):
        h('498dbf'+d(BUFFER)+' 31c0 b940000000 f348ab')
        h('498b8f'+d(BUFFER-8)+' ba'+d(len(packet)))
        j('4c8d05',name)
        h('41b900020000 498d87'+d(BUFFER)+' 4889442420 ff5118 4885c0')
        fail()
        h('498db7'+d(BUFFER))
    def compare(name,size):
        j('488d3d',name);h('b9'+d(size)+' f3a6');fail()
    L('guard_check');h('56 57 4883ec38 fc')
    step(1)
    h('4d85f6');fail('84')
    h('41817e0c48010000');fail('82')
    h('4983be4001000000');fail('84')
    h('49c787'+d(BUFFER-8)+'00000000')
    j('488d0d','guard_guid');h('31d2 4d8d87'+d(BUFFER-8))
    h('41ff9640010000 4885c0');fail()
    h('498b87'+d(BUFFER-8)+' 4885c0');fail('84')
    h('4883781800');fail('84')
    step(2);submit('guard_family',FAMILY)
    compare('guard_cap_header',len(CAP_HEAD))
    h('803e01');fail('87')  # TPMI_YES_NO moreData
    h('48ffc6');compare('guard_cap_tail',len(CAP_TAIL))
    step(3);submit('guard_public',NV_PUBLIC)
    compare('guard_expected',len(EXPECTED))
    step(4);h('41ff87'+d(PHASE+4)+' 31c0');j('e9','guard_return')
    L('guard_fail');h('b801000000 31d2')
    L('guard_return');h('4883c438 5f 5e c3')
    for label,blob in [('guid',GUID),('family',FAMILY),('public',NV_PUBLIC),
                       ('cap_header',CAP_HEAD),('cap_tail',CAP_TAIL),('expected',EXPECTED)]:
        L('guard_'+label);a.raw.extend(blob)

def emit(a):
    guard(a)
    for name in ('read','increment'):
        a.l('counter_'+name)
        a.h('4883ec28');a.r('e8','guard_check');a.h('4883c428 85c0')
        a.r('0f85','guard_denied')
        a.l('admitted_'+name);a.r('e9','raw_'+name)
    a.l('guard_denied');a.h('c3')
    class Private:
        raw=a.raw
        h=staticmethod(a.h)
        r=staticmethod(a.r)
        def l(self,label):
            a.l({'counter_read':'raw_read','counter_increment':'raw_increment'}.get(label,label))
    counter_io.emit(Private(),transport='tcg2')

def component():
    a=Bytes();emit(a)
    raw=a.finish()
    assert COMMANDS['define'] not in raw and counter_io.FRAME not in raw
    return raw,a.labels

if __name__=='__main__':
    raw,labels=component()
    if '--export' in sys.argv:
        with (HERE/'counter.bin').open('xb') as f:f.write(raw)
    assert raw==(HERE/'counter.bin').read_bytes()
    print('PASS TCG2 guarded counter',len(raw),hashlib.sha256(raw).hexdigest(),'NV name',NAME.hex())
