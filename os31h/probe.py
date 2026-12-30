"""Native deterministic namespace/transaction workload. Literal bytes only."""
import struct
F=0x19c000
Q=0x1a0000
BASE=bytes(range(192))
FINAL=bytes(255-i for i in range(192))
def emit(a):
    h,L,j=a.h,a.l,a.r
    u=lambda n:struct.pack('<I',n).hex()
    q=lambda n:struct.pack('<Q',n).hex()
    def imm(reg,n):
        h({'rax':'48b8','rbx':'48bb','rcx':'48b9'}[reg]+q(n&((1<<64)-1)))
    def call(name,result=0):
        j('e8',name);h('483d'+u(result&0xffffffff));j('0f85','panic')
        h('49ff87'+u(F+0x800))
    def put(off,b):
        for i in range(0,len(b),8):
            imm('rax',int.from_bytes(b[i:i+8].ljust(8,b'\0'),'little'))
            h('498987'+u(Q+off+i))
    def name(n):
        h('498dbf'+u(Q)+'31c0 b904000000 f348ab')
        put(0,n);imm('rcx',len(n))
    def create(kind,parent,n,want):
        name(n);imm('rax',kind);imm('rbx',parent);call('fs_create',want)
    def lookup(parent,n,want):
        name(n);imm('rbx',parent);call('fs_lookup',want)
    def write(i,b,want=0):
        h('498dbf'+u(Q+32)+'31c0 b918000000 f348ab')
        put(32,b);imm('rax',i);imm('rcx',len(b));call('fs_write',want)
    def rename(i,parent,n,want=0):
        name(n);imm('rax',i);imm('rbx',parent);call('fs_rename',want)
    def one(op,i,want=0):
        imm('rax',i);call(op,want)
    def read(i,b):
        one('fs_read',i,len(b))
        for off in range(0,256,8):
            imm('rax',int.from_bytes(b[off:off+8].ljust(8,b'\0'),'little'))
            h('493b87'+u(Q+256+off));j('0f85','panic')
    def ls(parent,cursor,want):
        imm('rbx',parent);imm('rax',cursor);call('fs_list',want)
    def control(off,n):
        h('4983bf'+u(F+off)+f'{n:02x}');j('0f85','panic')
    L('fs_probe');h('53 4883ec08')
    h('498b87'+u(F+16)+'4883f801');j('0f84','fs_probe_gen1')
    h('4883f802');j('0f84','fs_base_ready')
    h('4883f803');j('0f84','fs_probe_final');j('e9','panic')
    L('fs_probe_gen1')
    create(1,1,b'outside',-13)
    lookup(1,b'docs',-2);ls(1,0,0);call('fs_begin')
    create(1,1,b'docs',2);create(1,1,b'tmp',3)
    create(2,2,b'alpha',4);create(2,2,b'draft',5)
    create(1,2,b'sub',6);create(2,6,b'leaf',7);create(2,3,b'empty',8)
    write(4,BASE);write(5,b'draft');write(7,b'leaf')
    lookup(2,b'alpha',4);read(4,BASE);read(8,b'')
    create(2,2,b'alpha',-17);create(2,1,b'extra',-28)
    create(2,4,b'bad',-20);create(2,2,b'.',-22)
    create(2,2,b'a/b',-22);create(2,2,b'a\0b',-22)
    one('fs_remove',2,-39);one('fs_read',2,-21);rename(2,6,b'cycle',-20)
    ls(1,0,2);ls(1,2,3);ls(1,3,0);ls(2,0,4);ls(2,4,5);ls(2,5,6);ls(2,6,0)
    call('fs_commit')
    L('fs_base_ready')
    control(16,2);lookup(2,b'alpha',4);read(4,BASE)
    call('fs_begin');write(4,b'aborted');read(4,b'aborted');call('fs_abort');read(4,BASE)
    call('fs_begin');rename(4,3,b'renamed');write(4,FINAL)
    one('fs_remove',5);lookup(2,b'draft',-2)
    create(2,1,b'notes',5);write(5,b'Project Zero')
    lookup(2,b'alpha',-2);lookup(3,b'renamed',4);read(4,FINAL);read(5,b'Project Zero')
    call('fs_commit')
    L('fs_probe_final')
    control(16,3);control(48,0)
    lookup(1,b'docs',2);lookup(1,b'tmp',3);lookup(1,b'notes',5)
    lookup(2,b'alpha',-2);lookup(2,b'draft',-2);lookup(3,b'renamed',4)
    lookup(2,b'sub',6);lookup(6,b'leaf',7);lookup(3,b'empty',8)
    read(4,FINAL);read(5,b'Project Zero');read(7,b'leaf');read(8,b'')
    one('fs_stat',4);h('4983bf'+u(Q+256)+'02');j('0f85','panic')
    ls(1,0,2);ls(1,2,3);ls(1,3,5);ls(1,5,0);ls(2,0,6);ls(2,6,0);ls(3,0,4);ls(3,4,8);ls(3,8,0)
    create(2,1,b'outside',-13);control(48,0)
    h('31c0 4883c408 5b c3')
