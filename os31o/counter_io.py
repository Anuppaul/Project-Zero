"""Literal Microsoft x64 guest adapters for the disposable R31-O-C lab.
R14 boot services, R15 private state. RAX status, RDX counter on read.
TCG2 and external COM2 fixtures are separate images with no runtime fallback.
Never use this empty-owner developer NV index with real devices.
"""
import struct
from tpm_probe import COMMANDS, GUID, emit_response
FRAME=b'PZCT0001'

def emit(a, *, transport):
    if transport not in ('tcg2','test-com2'):
        raise ValueError(transport)
    h,L,r=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n).hex()
    def bad(c):r('0f'+c,'ct_bad')
    def buf():h('498d8f'+d(0x221000))
    for mode,read in [('read',1),('increment',0)]:
        L('counter_'+mode)
        h('53 56 57 4883ec30 fc')
        h('bb'+d(read)+' bf'+d(len(COMMANDS[mode])+(len(FRAME) if transport=='test-com2' else 0)))
        r('488d35','ct_'+mode)
        r('e9','ct_submit')
    L('ct_submit')
    buf();h('4889ca 31c0 41b840000000')
    L('ct_zero');h('488902 4883c208 41ffc8');r('0f85','ct_zero')
    if transport=='tcg2':
        h('4d85f6');bad('84')
        h('41817e0c48010000');bad('82')
        h('4983be4001000000');bad('84')
        r('488d0d','ct_guid');h('31d2 4d8d87'+d(0x221200))
        h('41ff9640010000 4885c0');bad('85')
        h('498b8f'+d(0x221200)+' 4885c9');bad('84')
        h('4883791800');bad('84')
        h('89fa 4989f0 41b900020000 498d87'+d(0x221000))
        h('4889442420 ff5118 4885c0');bad('85')
        h('41b800020000')
        L('ct_guid_jump');r('e9','ct_parse')
        L('ct_guid');a.raw.extend(GUID)
    else:
        # Keep firmware console polling from consuming the fixture bytes.
        # Scope IF masking to bounded test UART transfers only. The separate
        # firmware TCG2 path preserves the firmware interrupt environment.
        h('9c 58 4889442428 fa')
        # Test-only UART. Timeout, line fault or invalid TPM size stops the
        # operation. Each request is exactly one fixed TPM2 command.
        for port,value in ((0x2f9,0),(0x2fb,0x80),(0x2f8,1),(0x2f9,0),
                           (0x2fb,3),(0x2fa,7),(0x2fc,3)):
            h('66ba'+struct.pack('<H',port).hex()+' b0%02x ee'%value)
        L('ct_tx');h('66bafd02 b900008000')
        L('ct_wait_tx');h('ec a81e');bad('85')
        h('a820');r('0f85','ct_send')
        h('f390 ffc9');r('0f85','ct_wait_tx');r('e9','ct_bad')
        L('ct_send');h('66baf802 ac ee ffcf');r('0f85','ct_tx')
        buf();h('4889cf 4531c0 41b90a000000')
        L('ct_rx');h('66bafd02 b900008000')
        L('ct_wait_rx');h('ec a81e');bad('85')
        h('a801');r('0f85','ct_take')
        h('f390 ffc9');r('0f85','ct_wait_rx');r('e9','ct_bad')
        L('ct_take');h('66baf802 ec aa 41ffc0 4539c8');r('0f82','ct_rx')
        h('4183f80a');r('0f85','ct_parse')
        h('448b4ff8 410fc9 4183f90a');bad('82')
        h('4181f900020000');bad('87')
        h('4183f90a');r('0f87','ct_rx')
    L('ct_parse');buf();h('89da');r('e8','tpm_parse');r('e9','ct_done')
    L('ct_bad');h('b801000000 31d2')
    L('ct_done')
    if transport=='test-com2':h('ff742428 9d')
    h('4883c430 5f 5e 5b c3')
    emit_response(a)
    for name in ('read','increment'):
        L('ct_'+name)
        if transport=='test-com2':a.raw.extend(FRAME)
        a.raw.extend(COMMANDS[name])
