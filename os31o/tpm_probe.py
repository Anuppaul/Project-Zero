"""Literal x86-64 EFI TCG2 counter qualification, not production enrollment.

Only fixed commands on a disposable test TPM. Empty owner authorization is
intentionally lab-only. All firmware calls and TPM response admission are
native bytes. Python lays out literals and PE structures.
"""
from pathlib import Path
import sys,struct,uuid
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os31l'))
sys.path.insert(0,str(ROOT/'os31n'))
from manager_n import pack
from build import Bytes
GUID=uuid.UUID('607f766c-7455-42be-930b-e4d76db2720f').bytes_le
INDEX=0x01505a31
OWNER=0x40000001
PASSWORD=bytes.fromhex('400000090000000000')
def cmd(code,handles,params):
    b=b''.join(struct.pack('>I',x) for x in handles)+struct.pack('>I',len(PASSWORD))+PASSWORD+params
    return struct.pack('>HII',0x8002,10+len(b),code)+b
PUBLIC=struct.pack('>IHIHH',INDEX,0x000b,0x02020012,0,8)
COMMANDS={
 'define':cmd(0x12a,[OWNER],b'\0\0'+struct.pack('>H',len(PUBLIC))+PUBLIC),
 'increment':cmd(0x134,[OWNER,INDEX],b''),
 'read':cmd(0x14e,[OWNER,INDEX],struct.pack('>HH',8,0)),
}
MARK=b'PZTPM-O1\r\n'
def efi(mode):
    command=COMMANDS[mode]
    a=Bytes();h,L,r=a.h,a.l,a.r
    def j(cc,dst):r('0f'+cc,dst)
    d=lambda n:struct.pack('<I',n).hex()
    L('entry')
    # MS x64 entry rsp%16=8; reserve 56 bytes for shadows/arg5.
    h('4883ec38 fc 4989d5')
    r('e8','uart_init')
    # Check firmware system table pointer and BootServices LocateProtocol.
    h('4d85ed');j('84','fail')
    h('4d8b7560 4d85f6');j('84','fail')
    h('4983be4001000000');j('84','fail')
    r('488d0d','guid');h('31d2');r('4c8d05','protocol')
    h('41ff9640010000 4885c0');j('85','fail')
    r('488b0d','protocol');h('4885c9');j('84','fail')
    h('4883791800');j('84','fail')
    h('ba'+d(len(command)));r('4c8d05','command');h('41b900020000')
    r('488d05','response');h('4889442420 ff5118')
    h('4885c0');j('85','fail')
    # Call reusable native TPM response parser, never infer success from EFI.
    r('488d0d','response');h('ba'+d(1 if mode=='read' else 0)+' 41b800020000')
    r('e8','tpm_parse');h('4885c0');j('85','fail')
    r('488915','counter')
    r('e9','report')
    L('fail');h('b801000000');r('488905','status')
    L('report');r('488d0d','marker');h('ba'+d(len(MARK)));r('e8','tx')
    r('488d0d','status');h('ba10000000');r('e8','tx')
    L('halt');h('fa f4 ebfd')
    L('uart_init');h('66baf903 30c0 ee 66bafb03 b080 ee 66baf803 b001 ee 66baf903 30c0 ee 66bafb03 b003 ee 66bafa03 b0c7 ee 66bafc03 b00b ee c3')
    L('tx');h('4189d1')
    L('tx_next');h('448a01 66bafd03')
    L('tx_wait');h('ec a820');j('84','tx_wait')
    h('66baf803 4488c0 ee 48ffc1 41ffc9');j('85','tx_next');h('c3')
    emit_response(a)
    for name,data in [('guid',GUID),('command',command),('marker',MARK)]:
        L(name);a.raw.extend(data)
    return pack(a,b'R31-O TPM counter lab',aliases={'protocol':0x1000,'response':0x1200,'status':0x1400,'counter':0x1408})

def emit_response(a):
    """RCX buffer, EDX operation (0 empty/1 counter), R8D actual accessible
    capacity; return RAX status, RDX counter (zero on failure).
    Fixed command's session response requires empty nonce/HMAC and continueSession=1.
    """
    h,L,r=a.h,a.l,a.r
    def bad(cc):r('0f'+cc,'tpm_parse_bad')
    L('tpm_parse')
    h('4885c9');bad('84')
    h('83fa01');bad('87')
    h('4183f80a');bad('82')
    h('8b4102 0fc8 83f80a');bad('82')
    h('4439c0');bad('87')
    h('83790600');bad('85')
    h('6681398002');bad('85')
    h('85d2');r('0f85','tpm_parse_read')
    h('83f813');bad('85')
    h('83790a00');bad('85')
    h('81790e00000100');bad('85')
    h('80791200');bad('85')
    h('31c0 31d2 c3')
    L('tpm_parse_read')
    h('83f81d');bad('85')
    h('81790a0000000a');bad('85')
    h('6681790e0008');bad('85')
    h('81791800000100');bad('85')
    h('80791c00');bad('85')
    h('488b5110 480fca 31c0 c3')
    L('tpm_parse_bad');h('b801000000 31d2 c3')
