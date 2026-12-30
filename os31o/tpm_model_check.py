"""External independent real libtpms command-wire check, not a guest test.
Only a disposable emulator working directory, never a physical TPM.
"""
import ctypes as C,os,struct,tempfile
from pathlib import Path
from tpm_probe import COMMANDS,ROOT
lib=C.CDLL(str(ROOT/'vm-lab/root/usr/lib/x86_64-linux-gnu/libtpms.so.0'))
P=C.POINTER(C.c_ubyte);U=C.c_uint32
lib.TPMLIB_Process.argtypes=[C.POINTER(P),C.POINTER(U),C.POINTER(U),P,U]
lib.TPMLIB_Process.restype=U
lib.TPMLIB_ChooseTPMVersion.argtypes=[C.c_int]
lib.TPMLIB_MainInit.restype=U
lib.TPMLIB_GetState.argtypes=[C.c_int,C.POINTER(P),C.POINTER(U)]
lib.TPMLIB_SetState.argtypes=[C.c_int,P,U]
libc=C.CDLL(None);libc.free.argtypes=[C.c_void_p]
def send(wire):
    response=P();size=U();cap=U()
    cmd=(C.c_ubyte*len(wire)).from_buffer_copy(wire)
    rc=lib.TPMLIB_Process(C.byref(response),C.byref(size),C.byref(cap),cmd,len(wire))
    try:
        assert rc==0,rc
        return C.string_at(response,size.value)
    finally:
        if response:libc.free(response)
def status(res):return struct.unpack_from('>I',res,6)[0]
def read():
    res=send(COMMANDS['read'])
    assert status(res)==0 and len(res)==29,res.hex()
    n=struct.unpack_from('>Q',res,16)[0]
    print('libtpms counter',n,flush=True);return n
def main():
    cwd=os.getcwd()
    with tempfile.TemporaryDirectory(prefix='pz-model-') as tmp:
        os.chdir(tmp)
        try:
            assert lib.TPMLIB_ChooseTPMVersion(1)==0
            assert lib.TPMLIB_MainInit()==0
            assert status(send(bytes.fromhex('80010000000c000001440000')))==0
            assert status(send(COMMANDS['read']))!=0
            for key in ('define','increment'):
                response=send(COMMANDS[key]);assert status(response)==0 and len(response)==19,response.hex()
            a=read()
            assert status(send(COMMANDS['increment']))==0
            b=read();assert b==a+1
            state=P();n=U()
            assert lib.TPMLIB_GetState(1,C.byref(state),C.byref(n))==0
            saved=C.string_at(state,n.value);libc.free(state)
            lib.TPMLIB_Terminate()
            assert lib.TPMLIB_ChooseTPMVersion(1)==0
            buf=(C.c_ubyte*len(saved)).from_buffer_copy(saved)
            assert lib.TPMLIB_SetState(1,buf,len(saved))==0
            assert lib.TPMLIB_MainInit()==0
            assert status(send(bytes.fromhex('80010000000c000001440000')))==0
            assert read()==b
            print('PASS actual libtpms TPM2 command wire define/increment/read, permanent-state reload; external model not VM',flush=True)
        finally:
            lib.TPMLIB_Terminate();os.chdir(cwd)
if __name__=='__main__':main()
