"""Single-writer, private-directory file operations. Linux syscall ABI."""
from program import Image,Program,refuse,imm
name='snapshot'
def leaf():
    a=Image();h,j,L=a.h,a.rel,a.label
    h('4885ff');j('0f84','bad');h('488d4740 4839f8');j('0f82','bad')
    h('31c0')
    L('scan');h('0fb60c07 85c9');j('0f84','end')
    h('83f92e');j('0f85','char');h('85c0');j('0f84','bad');j('e9','next')
    L('char');h('83f95f');j('0f84','next');h('83f92d');j('0f84','next')
    h('8d51d0 83fa09');j('0f86','next');h('83c920 83e961 83f919');j('0f87','bad')
    L('next');h('ffc0 83f840');j('0f82','scan');j('e9','bad')
    L('end');h('85c0');j('0f84','bad');h('c3');refuse(a);return a.finish()
def fs():
    # dir, op, leaf (or getdents64 buffer), capacity for enumeration
    a=Image();h,j,L=a.h,a.rel,a.label
    h('85ff');j('0f88','bad');h('83fe02');j('0f84','list')
    h('57 56 52 4889d7');j('e8','name');h('5a 5e 5f 4885c0');j('0f88','done')
    h('89f0 4889d6')
    for n,tag in [(0,'dir'),(1,'read'),(3,'unlink'),(4,'mkdir'),(5,'rmdir')]:
        h('83f8%02x'%n);j('0f84',tag)
    j('e9','bad')
    L('dir');h('ba00000b00 b801010000 0f05 c3')
    L('read');h('ba00080a00 b801010000 0f05 4885c0');j('0f88','done')
    h('89c7 4881eca0000000 4889e6 b805000000 0f05 8b542418 4881c4a0000000 4885c0');j('0f88','close')
    h('81e200f00000 81fa00800000');j('0f85','close');h('89f8 c3')
    L('close');h('b803000000 0f05');j('e9','bad')
    L('list');h('4885d2');j('0f84','bad');h('488d41e8 483dE8FF0000');j('0f87','bad')
    h('4889d6 4801ca');j('0f82','bad');h('4889ca b8d9000000 0f05 c3')
    L('mkdir');h('bac0010000 b802010000 0f05 c3')
    L('rmdir');h('ba00020000');j('e9','remove')
    L('unlink');h('31d2')
    L('remove');h('b807010000 0f05')
    L('done');h('c3');refuse(a)
    L('name');a.b.extend(leaf());return a.finish()
stage=b'.pz-stage\0'
def publish():
    # Linux x86-64. r12 directory, r13 name, r14 bytes, r15 remaining, ebx stage fd.
    a=Image();h,j,L=a.h,a.rel,a.label
    h('85ff');j('0f88','bad');h('4881f900000100');j('0f87','bad')
    h('4885c9');j('0f84','begin');h('4885d2');j('0f84','bad')
    h('4889d0 4801c8');j('0f82','bad')
    L('begin');h('53 4154 4155 4156 4157 4189fc 4989f5 4989d6 4989cf 4889f7');j('e8','name')
    h('4885c0');j('0f88','end')
    h('4489e7');j('488d35','stage');h('bac1000a00 41ba80010000 b801010000 0f05 4885c0');j('0f88','end')
    h('89c3')
    L('write');h('4d85ff');j('0f84','flush')
    h('89df 4c89f6 4c89fa b801000000 0f05 4883f8fc');j('0f84','write')
    h('4885c0');j('0f8e','abort')
    h('4901c6 4929c7');j('e9','write')
    L('flush');h('89df b84a000000 0f05 4885c0');j('0f88','abort')
    h('89df b803000000 0f05 4885c0');j('0f88','end')
    h('4489e7');j('488d35','stage');h('4489e2 4d89ea b808010000 0f05 4885c0');j('0f88','end')
    # Rename succeeded. Failure to sync directory is a distinct ambiguous outcome.
    h('4489e7 b84a000000 0f05 4885c0');j('0f89','end')
    h('48c7c000f0ffff');j('e9','end')
    L('abort');h('89df b803000000 0f05 48c7c0fbffffff')
    L('end');h('415f 415e 415d 415c 5b c3');refuse(a)
    L('name');a.b.extend(leaf());L('stage');a.b.extend(stage);return a.finish()
def recover():
    a=Image();h,j,L=a.h,a.rel,a.label
    h('85ff');j('0f88','bad')
    j('488d35','stage');h('31d2 b807010000 0f05 4883f8fe');j('0f84','sync')
    h('4885c0');j('0f88','end')
    L('sync');h('b84a000000 0f05')
    L('end');h('c3');refuse(a);L('stage');a.b.extend(stage);return a.finish()
def records(t):return list(enumerate([leaf(),fs(),publish(),recover()],237))
def code():
    # stdin = S + bytes, R or L. Private dir inherited as fd 3.
    a=Program([100,101,238,239,240]);h,j,L,e=a.h,a.rel,a.label,a.ext
    h('4881ec10000100 4531e4')
    L('read');h('31ff 4a8d3424 ba02000100 4429e2 b900000100 39ca 0f47d1');e(100);a.guard();j('0f84','input')
    h('4101c4 4181fc01000100');j('0f87','fail');j('e9','read')
    L('input');h('4585e4');j('0f84','fail');h('bf03000000 803c2453');j('0f84','save')
    h('4183fc01');j('0f85','fail');h('803c2452');j('0f85','list')
    e(240);a.guard();j('e9','ok')
    L('list');h('803c244c');j('0f85','fail')
    L('batch');h('bf03000000 be02000000 4889e2 b900000100');e(238);a.guard();j('0f84','ok')
    h('4889c2 bf01000000 4889e6');e(101);a.guard();j('e9','batch')
    L('save');j('488d35','name');h('488d542401')
    # length = input size minus the op byte
    h('418d4c24ff');e(239);a.guard()
    L('ok');a.exits();L('name');a.b.extend(b'index.bin\0');return a.result()
