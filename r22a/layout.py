#!/usr/bin/env python3
"""Literal x86-64 instruction bytes; only relative displacement and ELF layout.
No instruction selection/encoding, compiler or assembler is used."""
import struct, pathlib, sys, hashlib
class Image:
    def __init__(self): self.b=bytearray(); self.labels={}; self.fix=[]
    def h(self,s): self.b.extend(bytes.fromhex(s))
    def label(self,s):
        assert s not in self.labels
        self.labels[s]=len(self.b)
    def rel(self,op,target):
        self.h(op); self.fix.append((len(self.b),target)); self.b.extend(b'\0'*4)
    def finish(self):
        for p,t in self.fix: struct.pack_into('<i',self.b,p,self.labels[t]-p-4)
        return bytes(self.b)
def build(mode):
    a=Image(); h=a.h; L=a.label; j=a.rel
    c=lambda t:j('e8',t)
    z=lambda t:j('0f84',t)
    nz=lambda t:j('0f85',t)
    neg=lambda t:j('0f88',t)
    # Linux initial stack, argc=2; parse decimal port; fixed stack workspace.
    h('48833c2402'); nz('fail'); h('488b7c2410'); c('parse'); h('85c0'); neg('fail')
    h('4189c4 4881ec00200000 4889e3')
    if mode=='client':
        # read stdin until EOF, max 4096 (4097 capacity incl overflow sentinel).
        h('31ff 488d7304 ba01100000'); c('collect'); h('85c0'); neg('fail')
        h('4189c6 488d7b04 4489f6'); c('digest'); h('4989c7')
        h('4489f0 0fc8 8903 4489e7 31f6'); c('open'); h('85c0'); neg('fail'); h('4189c5')
        h('4489ef 4889de 418d5604'); c('send'); h('85c0'); nz('fail')
        h('b830000000 4489ef be01000000 0f05 4885c0'); nz('fail')
        h('4489ef 488db310100000 ba0c000000'); c('fill'); h('85c0'); nz('fail')
        h('8b8310100000 0fc8 4439f0'); nz('fail')
        h('488b8314100000 480fc8 4c39f8'); nz('fail')
        h('4489ef 488db32c100000'); c('eof'); h('85c0'); nz('fail')
        h('bf01000000 488db310100000 ba0c000000'); c('write'); h('85c0'); nz('fail')
    else:
        h('4489e7 be01000000'); c('open'); h('85c0'); neg('fail'); h('4189c5')
        # announce only after listen; no address data emitted.
        h('c70352454144 66c74304590a bf01000000 4889de ba06000000'); c('write'); h('85c0'); nz('fail')
        L('accept'); h('b82b000000 4489ef 31f6 31d2 0f05 4883f8fc'); z('accept')
        h('85c0'); neg('fail'); h('4189c6 4489f7'); c('timeouts'); h('85c0'); nz('fail')
        h('4489f7 4889de ba04000000'); c('fill'); h('85c0'); nz('fail')
        h('8b03 0fc8 3d00100000'); j('0f87','fail'); h('4189c7')
        h('4489f7 488d7304 4489fa'); c('fill'); h('85c0'); nz('fail')
        h('4489f7 488db32c100000'); c('eof'); h('85c0'); nz('fail')
        h('488d7b04 4489fe'); c('digest'); h('480fc8 48898314100000 4489f8 0fc8 898310100000')
        h('4489f7 488db310100000 ba0c000000'); c('send'); h('85c0'); nz('fail')
    h('31ff'); j('e9','exit')
    L('fail'); h('bf01000000')
    L('exit'); h('b83c000000 0f05 0f0b')
    # parse(rdi) -> host-order port or -1. No sign/whitespace accepted.
    L('parse'); h('31c0')
    L('parse.loop'); h('0fb60f 84c9'); z('parse.end')
    h('83e930 83f909'); j('0f87','bad')
    h('6bc00a 01c8 3dffff0000'); j('0f87','bad')
    h('48ffc7'); j('e9','parse.loop')
    L('parse.end'); h('3d00040000'); j('0f82','bad'); h('c3')
    # open(edi host port, esi 0 connect/1 listen) -> fd or -1.
    L('open'); h('4154 4155 4156 4883ec20 4189fd 4189f6')
    h('b829000000 bf02000000 be01000800 31d2 0f05 85c0'); neg('open.bad')
    h('4189c4 89c7'); c('timeouts'); h('85c0'); nz('open.close')
    h('48c7042400000000 48c744240800000000 66c704240200 4489e8 86e0 6689442402 c74424047f000001')
    h('4489e7 4889e6 ba10000000 4585f6'); nz('bind')
    h('b82a000000 0f05 4885c0'); nz('open.close'); j('e9','open.good')
    L('bind'); h('b831000000 0f05 4885c0'); nz('open.close')
    h('b832000000 4489e7 be01000000 0f05 4885c0'); nz('open.close')
    L('open.good'); h('4489e0'); j('e9','open.ret')
    L('open.close'); h('b803000000 4489e7 0f05')
    L('open.bad'); h('b8ffffffff')
    L('open.ret'); h('4883c420 415e 415d 415c c3')
    # timeouts(edi fd): SOL_SOCKET SO_RCVTIMEO/SO_SNDTIMEO, struct timeval {1,0}.
    L('timeouts'); h('4883ec18 48c7042401000000 48c744240800000000')
    h('b836000000 be01000000 ba14000000 4989e2 41b810000000 0f05 4885c0'); nz('time.ret')
    h('b836000000 ba15000000 0f05')
    L('time.ret'); h('4883c418 c3')
    # read exact / write exact / send exact. Zero-length succeeds; EINTR retries.
    for name, sysbytes in [('fill','31c0'),('write','b801000000'),('send','b82c000000')]:
        L(name); h('4885d2'); z('ok')
        if name=='send': h('41ba00400000 4531c0 4531c9') # MSG_NOSIGNAL
        L(name+'.loop'); h(sysbytes+' 0f05 4883f8fc'); z(name+'.loop')
        h('4885c0'); j('0f8e','bad'); h('4801c6 4829c2'); nz(name+'.loop'); j('e9','ok')
    # eof(edi fd,rsi scratch) -> 0 only on EOF, otherwise -1; EINTR retry.
    L('eof'); h('ba01000000')
    L('eof.loop'); h('31c0 0f05 4883f8fc'); z('eof.loop')
    h('4885c0'); z('ok'); j('e9','bad')
    # collect(fd,dst,capacity) -> bytes collected at EOF; -1 on full/error.
    L('collect'); h('4989d0 4885d2'); z('bad')
    L('collect.loop'); h('31c0 0f05 4883f8fc'); z('collect.loop')
    h('4885c0'); neg('bad'); z('collect.end')
    h('4801c6 4829c2'); nz('collect.loop'); j('e9','bad')
    L('collect.end'); h('4c89c0 4829d0 c3')
    # digest(rdi bytes, esi length) -> uint64 FNV-1a. Zero-length valid.
    L('digest'); h('48b825232284e49cf2cb 49b8b301000000010000 85f6'); z('digest.end')
    L('digest.loop'); h('0fb60f 4831c8 490fafc0 48ffc7 ffce'); nz('digest.loop')
    L('digest.end'); h('c3')
    L('ok'); h('31c0 c3')
    L('bad'); h('b8ffffffff c3')
    code=a.finish()
    # 64-byte ELF header, RX PT_LOAD and explicit RW non-executable stack; no interpreter/dynamic section.
    entry=0x400000+176; size=176+len(code)
    elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,entry,64,0,0,64,56,2,0,0,0)
    ph=struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)
    stack=struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)
    return elf+ph+stack+code, {k:176+v for k,v in a.labels.items()}
if __name__=='__main__':
    out=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else pathlib.Path(__file__).parent); out.mkdir(exist_ok=True,parents=True)
    for mode in ('client','server'):
        binary,labels=build(mode)
        p=out/mode; p.write_bytes(binary);p.chmod(0o755)
        (out/(mode+'.hex')).write_text(binary.hex(' ',1)+'\n')
        (out/(mode+'.map')).write_text(''.join(f'{v:04x} {k}\n' for k,v in labels.items()))
        print(mode,len(binary),hashlib.sha256(binary).hexdigest())
