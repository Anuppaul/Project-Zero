"""Literal x86-64 for the separately signed Q35 recovery medium."""
from pathlib import Path
import struct,sys
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os43d'))
import native43d
import recovery43 as previous
from recovery43 import manager,d,boot42
media=boot42.media
S=512
FIRST=media.FIRST
EXPECTED=0x190000
CURRENT=0x260000
SCRATCH=0x330000
LIMIT=0x350000

def layout(pair,pin,primary):
    # Only the fixed deployment layout and its original pinned selector.
    # This checks PE placement. The lab signs and verifies both images separately.
    pristine,_=previous.selector(pair,pin)
    offset,size=struct.unpack_from('<II',primary,296)
    if offset!=len(pristine) or not 0<size<=8192 or offset+size!=len(primary):
        raise ValueError('expected the signed primary selector')
    body=bytearray(primary[:offset])
    body[216:220]=bytes(4)
    body[296:304]=bytes(8)
    if body!=pristine:raise ValueError('selector differs from the pinned deployment')
    disk=media.make(primary,True)
    fat=struct.unpack_from('<I',disk,FIRST*S+36)[0]
    file=FIRST+32+2*fat+3
    end=file+(len(primary)+S-1)//S
    assert (FIRST,fat,file)==(2048,754,3591) and end<=media.END+1
    assert disk[file*S:file*S+len(primary)]==primary
    assert (end-FIRST)*S<=CURRENT-EXPECTED==SCRATCH-CURRENT
    # Address, sector count and ordering are link-time constants. The
    # payload and its dependencies precede publication of the boot sector.
    spans=[('file',file,end-file),('directories',file-3,3),
           ('fat2',FIRST+32+fat,1),('fat1',FIRST+32,1),
           ('backup',FIRST+6,2),('fsinfo',FIRST+1,1),('vbr',FIRST,1)]
    data={name:bytes(disk[at*S:(at+count)*S]) for name,at,count in spans}
    expected=bytearray((end-FIRST)*S)
    for name,at,count in spans:
        assert FIRST<=at and at+count<=end
        expected[(at-FIRST)*S:(at-FIRST+count)*S]=data[name]
    assert expected==disk[FIRST*S:end*S]
    data['front']=bytes(disk[:34*S])
    data['rear']=bytes(disk[-33*S:])
    return spans,data

def emit(a,spans):
    h,L,r=a.h,a.l,a.r
    def call(name):r('e8',name)
    def fail(cc='85'):r('0f'+cc,'esp_fail')
    def check():h('4885c0');fail()
    def checked(name):call(name);check()
    def success():h('31c0 4883c438 c3')
    def begin(name):L(name);h('4883ec38 fc')
    def msg(name):r('488d0d','esp_msg_'+name);call('rel_receipt')
    def clear(buf,length):
        h('498dbf'+d(buf)+' 31c0 b9'+d(length//8)+' f348ab')
    def compare(left,right,length):
        h('498db7'+d(left))
        if isinstance(right,str):r('488d3d',right)
        else:h('498dbf'+d(right))
        h('b9'+d(length//8)+' f348a7')
    def transfer(at,length,buf,write=False):
        # No caller-selectable address or size. The BlockIO/Media/MediaId
        # triple is checked again at each call. RCX/RDX/R8/R9 + shadow slot.
        if write:
            assert (at,length,buf) in [(p,n*S,EXPECTED+(p-FIRST)*S) for _,p,n in spans]
        h('498b4f10 4885c9');fail('84')
        h('4c8b5108 4d3b5720');fail()
        h('418b12 413b5718');fail()
        h('41807a0501');fail()
        h('6641837a0600');fail()
        h('41817a0c00020000');fail()
        h('49817a18'+d(media.N-1));fail()
        h('418b4210 83f810');fail('87')
        h('448d48ff 4485c8');fail()
        h('41b8'+d(at)+' 41b9'+d(length)+' 498d87'+d(buf)+' 4889442420')
        h('ff5120' if write else 'ff5118');check()
    file=spans[0][1]
    total=(file-FIRST+spans[0][2])*S
    begin('esp_identity')
    for at,count,label in [(media.ID,1,'release_marker'),(0,34,'esp_front'),(media.N-33,33,'esp_rear')]:
        clear(SCRATCH,count*S)
        transfer(at,count*S,SCRATCH)
        compare(SCRATCH,label,count*S);fail()
    checked('same_nv')
    success()
    begin('esp_preflight')
    checked('esp_identity')
    clear(EXPECTED,total)
    for name,at,count in spans:
        r('488d35','esp_'+name)
        h('498dbf'+d(EXPECTED+(at-FIRST)*S)+' b9'+d(count*S//8)+' f348a5')
    clear(CURRENT,total)
    transfer(FIRST,total,CURRENT)
    # Reject metadata from another layout. The signed dedicated ESP
    # permits exact bytes and erasures, including a torn prior restore.
    h('498db7'+d(CURRENT)+' 498dbf'+d(EXPECTED)+' b9'+d((file-FIRST)*S))
    L('esp_metadata')
    h('ac 84c0');r('0f84','esp_next')
    h('3a07');fail()
    L('esp_next');h('48ffc7 ffc9');r('0f85','esp_metadata')
    success()
    begin('esp_restore')
    # R43 resolved the matching signed bank and reselected the primary.
    # Preserve that full bank at +0x2000 and EBX for the final dispatch.
    checked('esp_preflight')
    for name,at,count in spans:
        offset=(at-FIRST)*S
        n=count*S
        compare(CURRENT+offset,EXPECTED+offset,n)
        r('0f84','esp_skip_'+name)
        checked('esp_identity')
        msg(name)
        L('esp_write_'+name)
        transfer(at,n,EXPECTED+offset,True)
        checked('rel_flush')
        clear(CURRENT+offset,n)
        transfer(at,n,CURRENT+offset)
        compare(CURRENT+offset,EXPECTED+offset,n);fail()
        L('esp_skip_'+name)
    clear(CURRENT,total)
    transfer(FIRST,total,CURRENT)
    compare(CURRENT,EXPECTED,total);fail()
    checked('esp_identity')
    msg('verified')
    success()
    L('esp_fail');h('b801000000 4883c438 c3')
    for name in [s[0] for s in spans]+['verified','source','admitted']:
        L('esp_msg_'+name);a.raw.extend(b'PZ43E:'+name.upper().encode()+b'\r\n\0')

def selector(pair,pin,primary):
    if not __debug__:raise RuntimeError('enable layout assertions')
    if len(pin)!=32:raise ValueError('bank pin required')
    spans,data=layout(pair,pin,primary)
    pack=manager.pack
    class Rescue(previous.Scan):
        def invoke(self,target):
            self.r('e8',target);self.h('4885c0');self.r('0f85','rescue_bad')
        def notice(self,name):
            self.r('488d0d','esp_msg_'+name);self.r('e8','rel_receipt')
        def h(self,s):
            if s=='31db 49c787400d000000000000':
                self.l('esp_check_site')
                self.notice('source')
                self.invoke('esp_preflight')
                self.notice('admitted')
            super().h(s)
        def l(self,name):
            super().l(name)
            if name=='chosen':self.invoke('esp_restore')
    def finish(a,ro):
        assert a.labels['rel_run']<a.labels['esp_check_site']<a.labels['try_bank']<a.labels['chosen']
        emit(a,spans)
        base=manager.align(manager.TEXT+len(a.raw),4096)
        payload=bytearray(ro.ljust(S,b'\0'))
        for name,block in data.items():
            a.labels['esp_'+name]=base+len(payload)
            payload.extend(block)
        return pack(a,bytes(payload),state_bytes=LIMIT)
    with patch.object(previous,'Scan',Rescue),patch.object(manager,'pack',finish):
        return previous.selector(pair,pin)
