"""CPU test of the TCG2 adapter against synthetic EFI tables and captured
libtpms commands. No firmware or device claim. No external calls from guest.
"""
import ctypes as C, mmap, os, struct, tempfile
import counter_io as io
from tpm_probe import Bytes, GUID, COMMANDS
import tpm_model_check as engine

def captures():
    cwd=os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            assert engine.lib.TPMLIB_ChooseTPMVersion(1)==0
            assert engine.lib.TPMLIB_MainInit()==0
            assert engine.status(engine.send(bytes.fromhex('80010000000c000001440000')))==0
            missing=engine.send(COMMANDS['read'])
            assert engine.status(missing)!=0
            assert engine.status(engine.send(COMMANDS['define']))==0
            inc=engine.send(COMMANDS['increment'])
            first=engine.send(COMMANDS['read'])
            assert engine.status(engine.send(COMMANDS['increment']))==0
            second=engine.send(COMMANDS['read'])
            return missing,inc,first,second
        finally:
            engine.lib.TPMLIB_Terminate()
            os.chdir(cwd)

def main():
    missing,inc,first,second=captures()
    a=Bytes();h,L,r=a.h,a.l,a.r
    for name in ('read','increment'):
        L('entry_'+name)
        # SysV RDI state, RSI boot services, RDX out-value pointer
        h('4156 4157 53 4883ec20 4989ff 4989f6 4889d3')
        r('e8','counter_'+name)
        h('488913 4883c420 5b 415f 415e c3')
    L('locate')
    h('4885d2');r('0f85','error')
    h('488b01 498907 488b4108 49894708')
    h('498d8740000000 498900 498b4710 c3')
    L('submit')
    # Record This, input byte count and output capacity. Copy actual
    # request for host verification. The fifth parameter is on the stack.
    h('49894f20 49895728 4d894f30 4883fa40');r('0f87','error')
    h('4981f900020000');r('0f85','error')
    h('488b442428 49894738 56 57 4c89c6 498dbf80000000 4889d1 fc f3a4')
    h('498db700010000 4889c7 b900020000 f3a4 5f 5e 498b4718 c3')
    L('error');h('b801000000 c3')
    io.emit(a,transport='tcg2')
    raw=a.finish()
    code=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE)
    code.write(raw)
    ptr=C.addressof(C.c_char.from_buffer(code))
    assert C.CDLL(None).mprotect(C.c_void_p(ptr),C.c_size_t(len(raw)),mmap.PROT_READ|mmap.PROT_EXEC)==0
    addr=lambda label:ptr+a.labels[label]-0x1000
    f=C.CFUNCTYPE(C.c_uint64,C.c_void_p,C.c_void_p,C.POINTER(C.c_uint64))
    def test(name,wire,expected=None,case='normal'):
        state=C.create_string_buffer(0x224000);bs=C.create_string_buffer(0x148)
        s=C.addressof(state)
        struct.pack_into('<I',bs,12,0x140 if case=='short' else 0x148)
        struct.pack_into('<Q',bs,0x140,0 if case=='no_locate' else addr('locate'))
        struct.pack_into('<Q',state,0x58,0 if case=='no_submit' else addr('submit'))
        struct.pack_into('<QQ',state,16,int(case=='locate_error'),int(case=='efi_error'))
        C.memmove(s+0x100,wire,len(wire))
        val=C.c_uint64(99)
        status=f(addr('entry_'+name))(state,bs,C.byref(val))
        if expected is None:assert status!=0 and val.value==0,(name,case,status,val.value)
        else:assert status==0 and val.value==expected,(name,case,status,val.value)
        if case in ('normal','efi_error'):
            assert state.raw[:16]==GUID
            assert struct.unpack_from('<4Q',state,32)==(s+64,len(COMMANDS[name]),512,s+0x221000)
            assert state.raw[128:128+len(COMMANDS[name])]==COMMANDS[name]
        else:assert state.raw[32:64]==bytes(32)
    test('read',missing)
    test('increment',inc,0)
    test('read',first,1);test('read',second,2)
    for case in ('short','no_locate','locate_error','no_submit','efi_error'):
        test('read',first,case=case)
    print('PASS 9 actual x86-64 TCG2 adapter cases with synthetic EFI tables and real libtpms replies')
    print('PASS GUID, protocol pointer, input wire, output capacity, fifth argument, status, counter 1 and 2, error clearing')
    print('External ABI fixture only. Positive firmware TCG2 remains open.')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    main()
