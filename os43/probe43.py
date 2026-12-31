"""Standalone non-installing UEFI inventory and in-image RAM exercise."""
from native43 import ROOT,HERE,sys,d
from recovery43 import manager
import uuid
sys.path.append(str(ROOT/'os31o'))
from secure_chain import emit_gate

FIELDS=[
    ('CPUID',16),('ECX',20),('EXT',24),('HV',28),('SB',32),('TCG2',36),
    ('WIDTH',40),('HEIGHT',44),('PCI',48),('READ',52),('IDE',56),('AHCI',60),
    ('NVME',64),('NET',68),('USB',72),('AUDIO',76),('DISPLAY',80),('PIIX',84),
    ('NE2K',88),('SVGA',92),('IOERR',96),('SWEEPS',8),('RAMERR',12),('TSC_HI',100),('TSC_LO',104)]
def image():
    a=manager.Bytes()
    h,L,j=a.h,a.l,a.r
    def br(cc,label):j('0f'+cc,label)
    def inc(n):h('41ff47%02x'%n)
    def locate(label,skip):
        j('488d0d',label);h('31d2 4d8d8700010000 41ff9640010000 4885c0');br('85',skip)
        h('498b8700010000 4885c0');br('84',skip)
    L('entry')
    h('53 55 56 57 4154 4155 4156 4157 4883ec48 fc 4989d5')
    j('4c8d3d','release_state')
    h('4885d2');br('84','bad')
    h('4c8b7260 4c8b6240 488b4230 49898780010000 4d85e4');br('84','bad')
    h('4d85f6');br('84','bad')
    h('41817e0c48010000');br('82','bad')
    h('48b8'+b'PZQUAL43'.hex()+'498907')
    h('b801000000 0fa2 41894710 41894f14 c1e91f 41894f1c')
    h('b800000080 0fa2 3d01000080');br('82','bootstate')
    h('b801000080 0fa2 41895718')
    L('bootstate');h('4c89e9');j('e8','o_secure_gate');h('85c0');br('85','tpm')
    inc(32)
    L('tpm');locate('tcg','graphics')
    h('4883781800');br('84','graphics');inc(36)
    L('graphics');locate('gop','pci')
    h('488b4018 4885c0');br('84','pci')
    h('488b4008 4885c0');br('84','pci')
    h('488b4004 49894728')
    # EFI_PCI_IO_PROTOCOL.Pci.Read, three 32-bit header words per function.
    L('pci');h('b902000000');j('488d15','pci_guid')
    h('4531c0 4d8d8f08010000 498d8710010000 4889442420 41ff9638010000 4885c0');br('85','nopci')
    h('498baf08010000 4881fd00100000');br('87','nopci')
    h('4d8baf10010000 4d85ed');br('84','nopci')
    h('41896f30 31db')
    L('loop');h('4839eb');br('83','free')
    h('498b4cdd00');j('488d15','pci_guid')
    h('4d8d8700010000 41ff9698000000 4885c0');br('85','err')
    h('498b8f00010000 4885c9');br('84','err')
    h('4883793000');br('84','err')
    h('ba02000000 4531c0 41b903000000 498d8720010000 4889442420 ff5130 4885c0');br('85','err')
    inc(52)
    h('418b8720010000')
    for k,(ident,off) in enumerate([(0x70108086,84),(0x71118086,84),(0x802910ec,88),(0x040515ad,92)]):
        h('3d'+d(ident));br('85','id'+str(k));inc(off);L('id'+str(k))
    h('418b8728010000 c1e810')
    for k,(code,off) in enumerate([(0x0101,56),(0x0106,60),(0x0108,64),(0x0c03,72),(0x0401,76),(0x0403,76)]):
        h('3d'+d(code));br('85','dev'+str(k));inc(off);L('dev'+str(k))
    h('c1e808 83f802');br('85','video');inc(68)
    L('video');h('83f803');br('85','next');inc(80)
    L('next');h('ffc3');j('e9','loop')
    L('err');inc(96);j('e9','next')
    L('free');h('4c89e9 41ff5648');j('e9','ram')
    L('nopci');inc(96)
    # Exactly two MiB of this EFI application's own .data. Each sweep
    # writes an index-dependent sequence, verifies and inverts it, then
    # checks the inverse in descending order. A mismatch terminates early.
    L('ram');h('0faee8 0f31 48c1e220 4809d0 4989c5')
    h('48bd157c4a7fb979379e 31db')
    L('sweep');h('498dbf00000200 b900000400 4889e8 480fafc3')
    h('4989c0')
    L('write');h('48ab 4801e8 ffc9');br('85','write')
    h('0faef0 498db700000200 b900000400 4c89c0')
    L('invert');h('483906');br('85','ram_fail')
    h('48f716 4883c608 4801e8 ffc9');br('85','invert')
    h('0faef0 b900000400 48f7d0')
    L('read');h('4883ee08 4801e8 483906');br('85','ram_fail')
    h('ffc9');br('85','read')
    inc(8);h('ffc3 83fb20');br('82','sweep');j('e9','report')
    L('ram_fail');inc(12)
    L('report');h('0faee8 0f31 48c1e220 4809d0 4c29e8 41894768 48c1e820 41894764')
    title='Project Zero   /   R43 hardware inventory   /   HEX\r\n\r\n'
    slots=[]
    for i,(k,off) in enumerate(FIELDS):
        title+=k.rjust(8)+' '
        slots.append((off,len(title)*2))
        title+='00000000'+('  ' if i%3!=2 else '\r\n')
    title+='\r\n\r\nRAM test covers 2 MiB of private scratch.  Esc returns to firmware.\r\n'
    blob=(title+'\0').encode('utf-16-le')
    j('488d35','title');h('498dbf00040000 b9'+d(len(blob))+'f3a4')
    for off,to in slots:
        h('418b47%02x'%off+'498dbf'+d(1024+to));j('e8','hex')
    h('4c89e1 498d9700040000 41ff542408 4885c0');br('85','bad')
    h('41c7476c01000000')
    # Wait at most 90 seconds. Do not alter the firmware watchdog.
    h('bb84030000')
    L('wait')
    h('498b8f80010000 4885c9');br('84','done')
    h('498d9790010000 ff5108 4885c0');br('85','delay')
    h('664183bf9001000017');br('84','done')
    L('delay');h('b9a0860100 41ff96f8000000 ffcB');br('85','wait')
    L('done');h('41837f0c00');br('85','bad')
    h('31c0');j('e9','return')
    L('bad');h('48b80700000000000080')
    L('return');h('4883c448 415f 415e 415d 415c 5f 5e 5d 5b c3')
    L('hex');h('b908000000')
    L('digit');h('c1c004 89c2 83e20f 80fa0a');br('82','number')
    h('80c207')
    L('number');h('80c230 8817 4883c702 ffc9');br('85','digit');h('c3')
    emit_gate(a)
    for label,uid in [('tcg','607f766c-7455-42be-930b-e4d76db2720f'),('gop','9042a9de-23dc-4a38-96fb-7aded080516a'),('pci_guid','4cf5b200-68b8-4ca5-9eec-b23e3f50029a')]:
        L(label);a.raw.extend(uuid.UUID(uid).bytes_le)
    L('title');a.raw.extend(blob)
    return manager.pack(a,b'PZQUAL43'),a.labels
if __name__=='__main__':
    data,_=image()
    if '--export' in sys.argv:
        with (HERE/'QUALIFY.EFI').open('xb') as out:out.write(data)
    assert data==(HERE/'QUALIFY.EFI').read_bytes()
    print('PASS native UEFI inventory',len(data))
