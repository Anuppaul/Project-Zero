"""Actual VM provisioning discovery boundary check using a non-provisioning stub.

The stub always refuses after emitting an engine-entry receipt. It does not
implement provisioning, nor can it claim provisioning success. All media are
disposable regular-file copies.
"""
from pathlib import Path
import contextlib,gzip,sys,time
import manager
from manager import Bytes,TEXT,align
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31l'))
import vm_release as vm
from release_media import make
BEGIN=b'PZPROV:BEGIN\r\n'
TARGET=b'PZPROV:TARGET\r\n'
STUB=b'PZPROV:MANAGER-TEST-ONLY\r\n'
FAIL=b'PZPROV:FAIL\r\n'
S=512
OFF=manager.MARKER_LBA*S
N=(manager.LAST_BLOCK+1)*S
def artifact(mbr):
    a=Bytes();manager.emit(a)
    # Native stub: engine entry observable, no writes, always abort.
    a.l('prov_run');a.h('4883ec08');a.r('488d0d','stub_msg')
    a.r('e8','rel_receipt');a.h('4883c408 48b8');a.q(0x8000000000000015);a.h('c3')
    a.l('stub_msg');a.raw.extend(STUB+b'\0')
    ro=align(TEXT+len(a.raw),4096)
    a.labels['prov_seed_mbr']=ro
    return manager.pack(a,mbr)

def run():
    deployment=gzip.decompress((ROOT/'os31l/deployment.img.gz').read_bytes())
    mbr=deployment[:512]
    command=bytes(make(artifact(mbr)))
    claim=bytearray(N);claim[OFF:OFF+S]=manager.MARKER;claim=bytes(claim)
    cases=[]
    cases.append(('untagged all-zero disk',bytes(N),{},False))
    b=bytearray(claim);b[OFF+511]=1
    cases.append(('noncanonical claim tail',bytes(b),{},False))
    b=bytearray(claim);b[OFF+8]^=1
    cases.append(('wrong declared geometry',bytes(b),{},False))
    b=bytearray(claim);b[OFF:OFF+8]=b'PZRELID1'
    cases.append(('already published identity',bytes(b),{},False))
    b=bytearray(claim);b[0]=0x41
    cases.append(('foreign sector zero',bytes(b),{},False))
    cases.append(('multiple firmware-visible claims',claim,{'second_target':claim},False))
    cases.append(('read-only claim',claim,{'read_only':True},False))
    cases.append(('wrong whole-disk size',claim+bytes(S),{},False))
    cases.append(('fresh exact claim with zero MBR',claim,{},True))
    b=bytearray(claim);b[:S]=mbr
    cases.append(('exact claim with deterministic seed MBR',bytes(b),{},True))
    for name,disk,kw,admitted in cases:
        t=time.perf_counter()
        with contextlib.closing(vm.Guest(disk,command,**kw)) as g:
            out=g.until(FAIL,timeout=30)
            assert BEGIN in out and b'PZPROV:SUCCESS' not in out,out
            assert (TARGET in out)==admitted and (STUB in out)==admitted,out
            assert g.shutdown()==disk
            if 'second_target' in kw:assert (g.base/'other.img').read_bytes()==claim
        print(f'PASS native manager {"admission into refusing stub" if admitted else "pre-engine refusal"}: {name}; every attached disk byte unchanged; {time.perf_counter()-t:.3f}s')
if __name__=='__main__':run()
