"""Literal x86-64 two-stage UEFI authenticated boot qualification.
Firmware must enforce Secure Boot, and the loader independently authenticates
the exact child bytes before LoadImage/StartImage. Test chain, not R31-N
release-manager integration. Python places bytes and public constants only.
"""
import struct,uuid
from tpm_probe import Bytes,pack
from crypto import emit as emit_crypto
GUID=uuid.UUID('8be4df61-93ca-11d2-aa0d-00e098032b8c').bytes_le
BEGIN=b'PZO:LOADER\r\n'
GATE=b'PZO:SECURE\r\n'
VERIFIED=b'PZO:VERIFIED\r\n'
CHILD=b'PZO:CHILD\r\n'
DONE=b'PZO:DONE\r\n'
FAIL=b'PZO:DENIED\r\n'
def uart(a):
    h,L,r=a.h,a.l,a.r
    L('sc_uart');h('66baf903 30c0 ee 66bafb03 b080 ee 66baf803 b001 ee 66baf903 30c0 ee 66bafb03 b003 ee 66bafa03 b0c7 ee 66bafc03 b00b ee c3')
    L('sc_tx');h('4189d1')
    L('sc_next');h('448a01 66bafd03')
    L('sc_wait');h('ec a820');r('0f84','sc_wait')
    h('66baf803 4488c0 ee 48ffc1 41ffc9');r('0f85','sc_next');h('c3')
def msg(a,label,content):
    a.r('488d0d',label);a.h('ba'+struct.pack('<I',len(content)).hex());a.r('e8','sc_tx')
def child():
    a=Bytes();a.l('entry');a.h('4883ec28');a.r('e8','sc_uart');msg(a,'child_msg',CHILD);a.h('31c0 4883c428 c3')
    uart(a);a.l('child_msg');a.raw.extend(CHILD)
    return pack(a,b'PZO signed native child')
def emit_gate(a):
    h,L,r=a.h,a.l,a.r
    def bad(cc):r('0f'+cc,'o_gate_bad')
    L('o_secure_gate')
    h('53 4883ec40 4885c9');bad('84')
    h('48b8');a.q(0x5453595320494249);h('483901');bad('85')
    h('488b5958 4885db');bad('84')
    h('48b8');a.q(0x56524553544e5552);h('483903');bad('85')
    h('48837b4800');bad('84')
    for name,expect in [('o_secure_name',1),('o_setup_name',0)]:
        h('48c744243001000000 c6442438ff')
        r('488d0d',name);r('488d15','o_global_guid')
        h('4531c0 4c8d4c2430 488d442438 4889442420 ff5348 4885c0');bad('85')
        h('48837c243001');bad('85')
        h('807c2438'+f'{expect:02x}');bad('85')
    h('31c0 4883c440 5b c3')
    L('o_gate_bad');h('48c7c0f3ffffff 4883c440 5b c3')
    for label,data in [('o_global_guid',GUID),('o_secure_name','SecureBoot\0'.encode('utf-16-le')),('o_setup_name','SetupMode\0'.encode('utf-16-le'))]:
        L(label);a.raw.extend(data)
def loader(payload,mod,sig):
    assert 0<len(payload)<=0x200000 and len(mod)==len(sig)==256
    a=Bytes();h,L,r=a.h,a.l,a.r
    def fail(cc='85'):r('0f'+cc,'denied')
    n=struct.pack('<I',len(payload)).hex()
    L('entry');h('4154 4155 4156 4883ec40 fc 4989cc 4989d5')
    r('e8','sc_uart');msg(a,'begin',BEGIN)
    h('4c89e9');r('e8','o_secure_gate');h('4885c0');fail()
    msg(a,'gate',GATE)
    h('4d8b7560 4d85f6');fail('84')
    h('4983bec800000000');fail('84')
    h('4983bed000000000');fail('84')
    r('488d0d','payload');h('ba'+n);r('4c8d05','sig');r('4c8d0d','mod');r('e8','n_verify');h('4885c0');fail()
    msg(a,'verified',VERIFIED)
    # LoadImage(FALSE,parent,NULL,source,size,&child), firmware must admit child.
    h('31c9 4c89e2 4531c0');r('4c8d0d','payload')
    h('48c7442420'+n);r('488d05','handle');h('4889442428 41ff96c8000000 4885c0');fail()
    r('488b0d','handle');h('4885c9');fail('84')
    h('31d2 4531c0 41ff96d0000000 4885c0');fail()
    msg(a,'done',DONE);r('e9','halt')
    L('denied');msg(a,'denied_msg',FAIL)
    L('halt');h('fa f4 ebfd')
    uart(a);emit_gate(a);emit_crypto(a)
    for name,data in [('begin',BEGIN),('gate',GATE),('verified',VERIFIED),('done',DONE),('denied_msg',FAIL),('sig',sig),('mod',mod),('payload',payload)]:
        L(name);a.raw.extend(data)
    return pack(a,b'PZO native verified chain',aliases={'handle':0x1000})
