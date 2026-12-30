"""R31-D GDT/TSS/IDT construction; literal x86-64 bytes only.

Trusted R15 contains page-aligned resident report base. Emit into the existing
os31-boot Bytes builder; RIP-relative calls/handler addresses are fixed by it.
"""
import struct

GDT=0x131000
GDTR=GDT+0x40
IDTR=GDT+0x50
IDT=0x132000
TSS=0x133000
DIAG=0x134000
RSP0_TOP=0x13a000
IST1_TOP=0x13f000
IST2_TOP=0x144000
IST3_TOP=0x149000
GDT_LIMIT=0x27
IDT_LIMIT=0xfff
TSS_LIMIT=0x67

def emit(a,user=False):
    h,L,j=a.h,a.l,a.r
    def d(x):return struct.pack('<I',x).hex()
    def q(x):return struct.pack('<Q',x).hex()
    L('descriptor_init')
    # Privileged install: CLI throughout. Separate literal builder is testable
    # without privilege; same function is called by actual resident runtime.
    h('fa 4883ec08')
    j('e8','descriptor_build')
    h('4d8d87'+d(GDT))
    # Transitional old IDT remains active until CS/DS/ES/SS/TR valid under new GDT.
    # No IRQ is enabled at any point.
    h('410f015040')
    h('6a08')
    j('488d05','descriptor_reload_cs')
    h('50 48cb')
    L('descriptor_reload_cs')
    h('66b81000 8ed8 8ec0 8ed0 31c0 8ee0 8ee8')
    h('66b81800 0f00d8') # LTR AX, selector 24
    h('410f015850')      # LIDT [r8+0x50]
    h('31c0 4883c408 c3')

    L('descriptor_build')
    # Use only volatile GPRs; align stack for helper calls.
    h('4883ec08 fc')
    # Clear entire GDT and TSS pages, including all architecturally reserved bytes.
    for offset in (GDT,TSS):
        h('498dbf'+d(offset)+' 31c0 b900020000 f348ab')
    h('4d8d87'+d(GDT)+' 4d8d8f'+d(TSS)+' 4d8d97'+d(IDT))
    # Null descriptor zero. Ring-0 code (L=1 D=0) and data (L=0 D=1).
    # Accessed bits pre-set: no descriptor write needed after page protection.
    h('48b8'+q(0x00af9b000000ffff)+' 49894008')
    h('48b8'+q(0x00cf93000000ffff)+' 49894010')
    # Available 64-bit TSS descriptor at selector 0x18; LTR later sets busy bit.
    # Low word limit=103, system access 0x89, no granular/page flags.
    # Complete dynamic 64-bit base: low24->16..39, byte24->56..63, upper32->64..95.
    h('4c89c8 25ffffff00 48c1e010')
    h('48ba'+q(0x0000890000000067)+' 4809d0')
    h('4c89ca 81e2000000ff 48c1e220 4809d0 49894018')
    h('4c89c8 48c1e820 49894020')
    if user:
        h('48b8'+q(0x00cff3000000ffff)+' 49894028')
        h('48b8'+q(0x00affb000000ffff)+' 49894030')
    # TSS RSP0/IST1/IST2/IST3. Other RSP/IST/reserved fields remain zero.
    for field,target in ((4,RSP0_TOP),(36,IST1_TOP),(44,IST2_TOP),(52,IST3_TOP)):
        h('498d87'+d(target)+' 498941'+f'{field:02x}')
    # I/O bitmap starts one byte beyond TSS descriptor limit (no I/O bitmap).
    h('6641c741666800')
    # 10-byte GDTR and IDTR pseudodescriptors.
    h(('6641c740403700' if user else '6641c740402700')+' 4d894042')
    h('6641c74050ff0f 4d895052')
    # Write all 256 16-byte gates. RDI is contiguous gate pointer; helper
    # receives RAX absolute RIP-relative target, EDX precise 3-bit IST index.
    h('4c89d7')
    for vector in range(48):
        if vector<32:
            label=f'exc_{vector}'
            ist=2 if vector==8 else 3 if vector==2 else 1
        else:
            label=f'irq_{vector-32}'
            ist=0
        j('488d05',label)
        h('ba'+d(ist))
        j('e8','descriptor_gate')
        h('4883c710')
    h('b9'+d(80 if user else 208)+' ba01000000')
    L('descriptor_unexpected_loop')
    j('488d05','unexpected_vector')
    j('e8','descriptor_gate')
    h('4883c710 ffc9')
    j('0f85','descriptor_unexpected_loop')
    if user:
        # Only INT 0x80 admits CPL3; all other gates remain DPL0.
        j('488d05','task_syscall');h('31d2');j('e8','descriptor_gate')
        h('c64705ee 4883c710 b97f000000 ba01000000')
        L('descriptor_unexpected_tail');j('488d05','unexpected_vector')
        j('e8','descriptor_gate');h('4883c710 ffc9');j('0f85','descriptor_unexpected_tail')
    h('31c0 4883c408 c3')

    # Gate encoding: offset[15:0], selector 8, IST, P=1/DPL=0/type=interrupt,
    # offset[31:16], offset[63:32], zero reserved. RDI/EDX/RCX unchanged.
    L('descriptor_gate')
    h('668907 66c747020800 885704 c647058e')
    h('48c1e810 66894706 48c1e810 894708 c7470c00000000 c3')
