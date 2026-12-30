"""Literal-byte Ring 3 IPC conformance tasks."""
import struct
P=4096
USER=0x8000000000
DATA=USER+P
MASK=(1<<64)-1
H0=1<<32
H1=H0|1
H2=2<<32

def emit(a):
    h,L,j=a.h,a.l,a.r
    def q(n):return struct.pack('<Q',n&MASK).hex()
    def d(n):return struct.pack('<I',n).hex()
    def pad(byte):a.raw.extend(bytes([byte])*(-(0x1000+len(a.raw))%P))
    for i in range(10):
        pad(0x90);L(f'user_code_{i}')
        start=len(a.raw);bad=f'user_bad_{i}'
        def eq(reg,value):
            h('49ba'+q(value)+{'rax':'4c39d0','rbx':'4c39d3','rcx':'4c39d1','rdx':'4c39d2','rsi':'4c39d6','rdi':'4c39d7','rsp':'4c39d4'}[reg])
            j('0f85',bad)
        def invoke(op,arg,rdx=0,rsi=0):
            h('48b8'+q(op)+'48bb'+q(arg)+'48ba'+q(rdx)+'48be'+q(rsi))
            h('48bf'+q(0x1234567800000000+i)+'48b9'+q(0x7263344455667788+i)+' cd80')
            eq('rbx',arg);eq('rcx',0x7263344455667788+i)
            eq('rsp',USER+0x4000)
        def call(op,arg,result,rdx=0,rsi=0,received=None):
            invoke(op,arg,rdx,rsi);eq('rax',result)
            if received is None:
                eq('rdx',rdx);eq('rsi',rsi);eq('rdi',0x1234567800000000+i)
            else:
                payload,sender,seq=received
                eq('rdx',payload);eq('rsi',sender);eq('rdi',seq)
        def recv_wait(arg,payload,seq,tag):
            h('41bc18000000')
            L(f'user_poll_{i}_{tag}')
            invoke(0x12,arg)
            h('4883f8f5');j('0f85',f'user_recv_{i}_{tag}')
            eq('rdx',0);eq('rsi',0);eq('rdi',0x1234567800000000+i)
            h('41ffcc');j('0f85',f'user_poll_{i}_{tag}');j('e9',bad)
            L(f'user_recv_{i}_{tag}')
            eq('rax',0);eq('rdx',payload);eq('rsi',1);eq('rdi',seq)
        def marker():
            h('48b8'+q(DATA)+'48ba'+f'PZIPC{i}OK'.encode().hex()+'48895018')
        if i<2:
            h('b9'+d(24_000_000))
            L(f'user_delay_{i}');h('ffc9');j('0f85',f'user_delay_{i}')
            call(0x10,0,H0);call(0x10,1,H1)
            if i==0:
                recv_wait(H1,0x200,1,'initial')
                call(0x12,H0,0,received=(0x100,1,1))
                call(0x12,H0,0,received=(0x101,1,2))
                call(0x13,H0,-22,rdx=10)
                call(0x13,H0,-22,rdx=0)
                call(0x13,H0,0,rdx=1)
                call(0x12,H0,-116)
                call(0x10,0,H2)
                call(0x12,H2,-11)
                call(0x11,H2,-13,rdx=0x999)
                call(0x13,H2,-13,rdx=1)
                recv_wait(H1,0x201,2,'final')
            else:
                for n in range(4):call(0x11,H0,0,rdx=0x100+n,rsi=0xfeed)
                call(0x11,H0,-11,rdx=0x104,rsi=0xfeed)
                call(0x12,H1,-13)
                call(0x13,H1,-13,rdx=0)
                call(0x11,H1,0,rdx=0x200,rsi=0xfeed)
                h('41bc18000000')
                L('user_poll_1_revoked');invoke(0x10,0)
                h('4883f8f3');j('0f84','user_revoked_1')
                eq('rax',H0);eq('rdx',0);eq('rsi',0)
                h('41ffcc');j('0f85','user_poll_1_revoked');j('e9',bad)
                L('user_revoked_1')
                eq('rdx',0);eq('rsi',0);eq('rdi',0x1234567800000001)
                call(0x11,H0,-116,rdx=0x105,rsi=0)
                call(0x11,H2,-13,rdx=0x106,rsi=0)
                call(0x11,H1,0,rdx=0x201,rsi=0xfeed)
            marker();h('b802000000 cd80')
            L(bad);h('0f0b')
        elif i==2:
            call(0x10,0,-13);call(0x10,1,-13)
            call(0x11,H1,-13,rdx=0x300,rsi=1)
            call(0x12,H1,-13)
            call(0x13,H1,-13,rdx=1)
            call(0x10,2,-22)
            call(0x11,(1<<32)|2,-22,rdx=0x301)
            call(0x11,1,-22,rdx=0x302)
            call(0xffff,H1,-38)
            marker()
            h('48b8'+q(DATA)+'488b004805'+d(0x1b0000))
            L('user_fault_2');h('488b00 0f0b')
            L(bad);h('0f0b')
        elif i==3:
            h('48bc'+q(USER+3*P));L('user_fault_3');h('50 0f0b')
        elif i==4:
            h('48b8'+q(USER));L('user_fault_4');h('c60090 0f0b')
        elif i==5:
            h('48b8'+q(DATA+0x80)+'66c7000f0b');L('user_fault_5');h('ffe0 0f0b')
        elif i==6:
            L('user_fault_6');h('fa 0f0b')
        elif i==7:
            L('user_fault_7');h('0f0b')
        elif i==8:
            L('user_fault_8');h('660fefc0 0f0b')
        elif i==9:
            h('48b8'+q(DATA)+'8b5010');L('user_fault_9');h('ec 0f0b')
        assert 0<len(a.raw)-start<P,(i,len(a.raw)-start)
        pad(0xcc)
    L('user_code_end')
