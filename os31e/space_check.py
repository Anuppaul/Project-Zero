"""Independent physical page-table and user memory oracle for a stopped VM.

No imports from emitters, layout, scheduler or user payload generators.
Called after every user task has retired and the kernel has resumed.
"""
import struct

P=4096
N=10
USER=0x8000000000
ADDR=0x000ffffffffff000
NX=1<<63
A,D=1<<5,1<<6
PRESENT,RW,US=1,2,4
FLAGS=ADDR|NX|PRESENT|RW|US|A|D


def _exact(actual,expected,name):
    assert len(actual)==len(expected)
    if actual!=expected:
        i=next(i for i,(x,y) in enumerate(zip(actual,expected)) if x!=y)
        raise AssertionError((name,hex(i),actual[i],expected[i]))


def _worker_value(task):
    # Independent geometric series, not the emitter's affine composition.
    mod=1<<64;M=1664525;n=12_000_000
    seed=0x0123456789abcdef ^ (task*0x13579bdf2468ace0)
    inc=0x9e3779b97f4a7c15 ^ (task*0x0102030405060708)
    geom=(pow(M,n,mod*(M-1))-1)//(M-1)
    return (seed*pow(M,n,mod)+inc*geom)%mod


def check(g,p,base,sections,efi):
    kernel_root=p+0x123000
    kernel_raw=g.memory(kernel_root,12*P)
    task_start=p+0x150000
    task_raw=g.memory(task_start,N*6*P)
    kernel_tables={kernel_root+i*P:kernel_raw[i*P:(i+1)*P] for i in range(12)}
    table_bytes=dict(kernel_tables)
    blocks=[]
    for i in range(N):
        b=task_start+i*6*P;blocks.append(b)
        for j in range(4):
            off=b-task_start+j*P
            table_bytes[b+j*P]=task_raw[off:off+P]

    def walk(root,allowed):
        visited=set();leaves={}
        def visit(addr,level,prefix,w,x,u):
            assert addr in allowed and addr not in visited,(hex(root),hex(addr),level)
            visited.add(addr)
            for slot,ent in enumerate(struct.unpack('<512Q',table_bytes[addr])):
                if not ent&PRESENT:
                    assert ent==0,(hex(root),level,slot,hex(ent))
                    continue
                assert ent&~FLAGS==0,(hex(root),level,slot,hex(ent))
                if addr in kernel_tables:assert ent&US==0,(hex(addr),level,slot)
                if level>1:assert ent&D==0,(hex(root),level,slot,hex(ent))
                va=prefix|(slot<<(12+9*(level-1)))
                assert va<(1<<47),(hex(root),hex(va))
                child=ent&ADDR
                access=(w and bool(ent&RW), x and not bool(ent&NX),u and bool(ent&US))
                if level>1:visit(child,level-1,va,*access)
                else:
                    assert child+P<=g.ram*1024**2 and va not in leaves,(hex(root),hex(va),hex(child))
                    assert not(access[0] and access[1]),(hex(root),hex(va))
                    leaves[va]=(child,*access)
        visit(root,4,0,True,True,True)
        return leaves,visited

    kernel_leaves,kernel_visited=walk(kernel_root,set(kernel_tables))
    assert all(not u for _,_,_,u in kernel_leaves.values())
    assert len({pa for pa,_,_,_ in kernel_leaves.values()})==len(kernel_leaves)
    kernel_entry=struct.unpack_from('<Q',kernel_raw)[0]
    k_norm=kernel_entry&~A
    assert k_norm==(p+0x124000)|3
    # Dedicated user code is the final ten full .text pages; none may alias
    # privileged dispatch/scheduler/exception text, data, or table pages.
    vs,va,rs,ro,_=sections['.text']
    assert vs%P==0 and va%P==0 and rs>=vs and vs>N*P
    first_user_code=base+va+vs-N*P
    efi_text_end=ro+vs
    assert efi_text_end<=len(efi)
    all_user_phys=set()
    for task,b in enumerate(blocks):
        code=first_user_code+task*P;data=b+4*P;stack=b+5*P
        assert len({code,data,stack})==3
        assert not all_user_phys.intersection((code,data,stack)),task
        all_user_phys.update((code,data,stack))
        raw=task_raw[b-task_start:b-task_start+6*P]
        expected=bytearray(4*P)
        for off,value in ((0,k_norm),(8,(b+P)|7),
                         (P,(b+2*P)|7),(2*P,(b+3*P)|7),
                         (3*P,code|5),(3*P+8,data|7|NX),(3*P+24,stack|7|NX)):
            struct.pack_into('<Q',expected,off,value)
        normalized=bytearray(4*P)
        for off in range(0,4*P,8):
            entry=struct.unpack_from('<Q',raw,off)[0]
            # Hardware A/D may vary on present entries only.
            if not struct.unpack_from('<Q',expected,off)[0]:assert entry==0,(task,hex(off),hex(entry))
            struct.pack_into('<Q',normalized,off,entry&~(A|D if off>=3*P else A))
        _exact(normalized,expected,('task paging',task))
        # Each task actually fetched its own code. Require the hardware
        # accessed chain, plus dirty bits on the successful user stores.
        for off in (8,P,2*P,3*P):
            assert struct.unpack_from('<Q',raw,off)[0]&A,(task,hex(off))
        if task in (0,1,5):
            ent=struct.unpack_from('<Q',raw,3*P+8)[0]
            assert ent&(A|D)==A|D,(task,'data A/D',hex(ent))
        if task in (0,1):
            ent=struct.unpack_from('<Q',raw,3*P+24)[0]
            assert ent&(A|D)==A|D,(task,'stack A/D',hex(ent))
        private={b+j*P for j in range(4)}
        actual,visited=walk(b,(kernel_visited-{kernel_root})|private)
        assert visited==(kernel_visited-{kernel_root})|private,task
        target={USER:(code,False,True,True),USER+P:(data,True,False,True),
                USER+3*P:(stack,True,False,True)}
        assert not set(target).intersection(kernel_leaves)
        assert actual==kernel_leaves|target,(task,len(actual),len(kernel_leaves))
        ref=efi[efi_text_end-N*P+task*P:efi_text_end-(N-task-1)*P]
        assert len(ref)==P and ref[-32:]==b'\xcc'*32,task
        _exact(g.memory(code,P),ref,('user code',task))
        for pa,w,x in ((code,False,True),(data,True,False),(stack,True,False)):
            assert kernel_leaves[pa]==(pa,w,x,False),(task,hex(pa))
        expected_data=bytearray(P);expected_stack=bytearray(P)
        struct.pack_into('<QQ',expected_data,0,p,task)
        if task in (0,1):
            struct.pack_into('<Q',expected_data,16,_worker_value(task))
            expected_data[24:32]=f'PZWORK0{task}'.encode()
            expected_data[32:40]=f'PZYIELD{task}'.encode()
            struct.pack_into('<Qq',expected_data,40,12_000_000,-38)
            for off,index in ((-48,10),(-40,9),(-32,2),(-24,4),(-16,5),(-8,1)):
                sentinel=0x1122334400000000|(task<<24)|(index*0x010101)
                struct.pack_into('<Q',expected_stack,P+off,sentinel)
        elif task==5:expected_data[0x80:0x82]=b'\x0f\x0b'
        _exact(raw[4*P:5*P],expected_data,('task data',task))
        _exact(raw[5*P:6*P],expected_stack,('task stack',task))
    assert len(all_user_phys)==N*3
    print(f'  exact 10 task roots and 40 private paging pages; {len(kernel_leaves)} supervisor leaves shared identically; each task has only 3 user leaves, 2 guard holes; exact 10 private data/stack pairs and 10 distinct immutable user code pages')
    return all_user_phys
