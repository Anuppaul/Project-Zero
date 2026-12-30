"""R31-E ten isolated literal x86-64 CPL3 payload pages."""
import struct
P=4096
USER=0x8000000000
DATA=USER+P
GUARD=USER+2*P
STACK=USER+4*P
N=12_000_000
M=1664525
MASK=(1<<64)-1
MOV={'rax':'48b8','rcx':'48b9','rdx':'48ba','rbx':'48bb','rbp':'48bd',
     'rsi':'48be','rdi':'48bf','r8':'49b8','r9':'49b9','r10':'49ba',
     'r11':'49bb','r12':'49bc','r13':'49bd','r14':'49be','r15':'49bf'}
CMP={'rax':'4839c8','rdx':'4839ca','rbx':'4839cb','rsp':'4839cc',
     'rbp':'4839cd','rsi':'4839ce','rdi':'4839cf','r8':'4939c8',
     'r9':'4939c9','r10':'4939ca','r11':'4939cb','r12':'4939cc',
     'r13':'4939cd','r14':'4939ce','r15':'4939cf'}

def seed(task):
    return 0x0123456789abcdef ^ (task*0x13579bdf2468ace0)

def increment(task):
    return 0x9e3779b97f4a7c15 ^ (task*0x0102030405060708)

def work_result(task):
    # Closed-form affine composition; only expected immediate is packed.
    x,m,b,n=seed(task),M,increment(task),N
    while n:
        if n&1:x=(m*x+b)&MASK
        b=(m*b+b)&MASK
        m=(m*m)&MASK
        n>>=1
    return x

def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n).hex()
    def q(n):return struct.pack('<Q',n&MASK).hex()
    def mov(reg,val):h(MOV[reg]+q(val))
    def expect(reg,val,bad):
        mov('rcx',val);h(CMP[reg]);j('0f85',bad)
    def pad(byte):
        a.raw.extend(bytes([byte])*(-(0x1000+len(a.raw))%P))

    for task in range(10):
        pad(0x90)
        L('user_code_'+str(task))
        start=len(a.raw)
        bad='user_bad_'+str(task)
        if task<2:
            def check():
                j('0f85',bad)
            def check_flags():
                h('4883ec30 9c58 48c74424f800000000 4883c430 2500360000 3d00020000');check()
            def check_registers():
                for reg,val in sentinels.items():
                    expect(reg,val,bad)
            sentinels={
                reg:0x1122334400000000|(task<<24)|(i*0x010101)
                for i,reg in enumerate(('rbx','rbp','rsi','rdi','r8','r9','r10','r11','r12','r13','r14'),1)
            }
            sentinels['rdx']=increment(task)
            sentinels['r15']=DATA
            # CPL3 flags and own private data page.
            check_flags()
            mov('r15',DATA)
            h('49837f08'+f'{task:02x}');check()
            expect('rsp',STACK,bad)
            for reg,val in sentinels.items():
                mov(reg,val)
            # Six distinct 64-bit stack canaries, ordinary stack stores.
            h('53 4150 57 55 4154 4155')
            mov('rax',seed(task))
            h('b9'+d(N))
            L('user_loop_'+str(task))
            h('4869c0'+d(M)+' 4801d0 ffc9')
            j('0f85','user_loop_'+str(task))
            # All interrupted GPRs checked, including loop RAX and RCX.
            h('4885c9');check()
            expect('rax',work_result(task),bad)
            check_registers()
            expect('rsp',STACK-48,bad)
            for cmp in ('4c39e9','4c39e1','4839e9','4839f9','4c39c1','4839d9'):
                h('59 '+cmp);check()
            expect('rsp',STACK,bad)
            h('49894710')
            mov('rax',int.from_bytes((f'PZWORK0{task}').encode(),'little'))
            h('49894718')
            # Unsupported syscall: exact -ENOSYS, registers preserved.
            ret_rcx=0xabcdef1122334400|task
            mov('rcx',ret_rcx)
            h('b8ffff0000 cd80 4883f8da');check()
            mov('rax',ret_rcx);h('4839c1');check()
            check_registers()
            expect('rsp',STACK,bad)
            h('49c74730daffffff')  # exact -38 signed qword after validation
            # Real yield: resume at next instruction after dispatch.
            mov('rcx',ret_rcx)
            h('b801000000 cd80 4885c0');check()
            mov('rax',ret_rcx);h('4839c1');check()
            check_registers()
            expect('rsp',STACK,bad)
            check_flags()
            mov('rax',int.from_bytes((f'PZYIELD{task}').encode(),'little'))
            h('49894720')
            h('49c74728'+d(N))
            h('b802000000 cd80')
            L(bad);h('0f0b')
        elif task==2:
            mov('rax',DATA)
            h('488b00')  # private data contains supervisor report VA
            L('user_fault_2');h('488b00')
            h('0f0b')
        elif task==3:
            h('48bc'+q(USER+3*P))  # bottom of mapped stack
            L('user_fault_3');h('50')  # PUSH crosses into unmapped guard
            h('0f0b')
        elif task==4:
            mov('rax',USER)
            L('user_fault_4');h('c60090')
            h('0f0b')
        elif task==5:
            mov('rax',DATA+0x80)
            h('66c7000f0b')
            L('user_fault_5');h('ffe0')  # actual saved RIP = target DATA+0x80
            h('0f0b')
        elif task==6:
            L('user_fault_6');h('fa')
            h('0f0b')
        elif task==7:
            L('user_fault_7');h('0f0b')
        elif task==8:
            L('user_fault_8');h('660fefc0')  # PXOR XMM0,XMM0
            h('0f0b')
        elif task==9:
            h('66ba2100')  # IN from PIC data port; only reads if containment fails
            L('user_fault_9');h('ec')
            h('0f0b')
        assert 0<len(a.raw)-start<P
        pad(0xcc)  # no other task code in the page
    L('user_code_end')
