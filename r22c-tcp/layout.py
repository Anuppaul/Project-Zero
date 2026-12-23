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
        # read stdin after 12-byte request header, until EOF, max 4096 (4097 capacity incl overflow sentinel).
        h('31ff 488d730c ba01100000'); c('collect'); h('85c0'); neg('fail')
        h('4189c6 488d7b0c 4489f6'); c('digest'); h('4989c7')
        h('48b8505a545801010000 488903 4489f0 0fc8 894308'); c('start'); h('85c0'); nz('fail'); h('4489e7 31f6'); c('open'); h('85c0'); neg('fail'); h('4189c5')
        h('4489ef'); c('peer'); h('85c0'); nz('fail')
        h('4489ef 4889de 418d560c'); c('send'); h('85c0'); nz('fail')
        h('b830000000 4489ef be01000000 0f05 4885c0'); nz('fail')
        h('4489ef 488db310100000 ba14000000'); c('fill'); h('85c0'); nz('fail')
        h('48b8505a545801020000 48398310100000'); nz('fail')
        h('8b8318100000 0fc8 4439f0'); nz('fail')
        h('488b831c100000 480fc8 4c39f8'); nz('fail')
        h('4489ef 488db32c100000'); c('eof'); h('85c0'); nz('fail')
        h('bf01000000 488db318100000 ba0c000000'); c('write'); h('85c0'); nz('fail')
    else:
        h('4489e7 be01000000'); c('open'); h('85c0'); neg('fail'); h('4189c5')
        # Start one budget before publishing READY; includes accept.
        c('start'); h('85c0'); nz('fail')
        h('c70352454144 66c74304590a bf01000000 4889de ba06000000'); c('write'); h('85c0'); nz('fail')
        h('4489ef'); c('accept'); h('85c0'); neg('fail'); h('4189c6')
        h('4489f7'); c('peer'); h('85c0'); nz('fail')
        h('4489f7 4889de ba0c000000'); c('fill'); h('85c0'); nz('fail')
        h('48b8505a545801010000 483903'); nz('fail')
        h('8b4308 0fc8 3d00100000'); j('0f87','fail'); h('4189c7')
        h('4489f7 488d730c 4489fa'); c('fill'); h('85c0'); nz('fail')
        h('4489f7 488db32c100000'); c('eof'); h('85c0'); nz('fail')
        h('488d7b0c 4489fe'); c('digest'); h('480fc8 4889831c100000 4489f8 0fc8 898318100000 48b8505a545801020000 48898310100000')
        h('4489f7 488db310100000 ba14000000'); c('send'); h('85c0'); nz('fail')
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
    # now() -> signed monotonic ns or -1. Linux clock_gettime syscall.
    L('now'); h('4883ec18 b8e4000000 bf01000000 4889e6 0f05 4885c0'); nz('now.bad')
    h('4869042400ca9a3b 4803442408 4883c418 c3')
    L('now.bad'); h('4883c418'); j('e9','bad64')
    L('start'); c('now'); h('4885c0'); neg('bad')
    h('480500ca9a3b 48898338100000 31c0 c3')
    # Private app context: RBX points to caller workspace, +0x1038 deadline.
    L('remaining'); c('now'); h('4885c0'); neg('bad64')
    h('488b9338100000 4829c2 4889d0 4885c0'); j('0f8e','bad64'); h('c3')
    L('bad64'); h('48c7c0ffffffff c3')
    # wait(edi fd, esi POLLIN/POLLOUT) -> 0 when ready or -1. Poll timeout
    # rounds up to ms; every caller rechecks absolute time before further I/O.
    L('wait'); h('4883ec18 893c24 6689742404 66c74424060000')
    L('wait.loop'); c('remaining'); h('4885c0'); neg('wait.bad')
    h('48053f420f00 31d2 b940420f00 48f7f1 89c2 b807000000 4889e7 be01000000 0f05 4883f8fc'); z('wait.loop')
    h('4885c0'); j('0f8e','wait.bad')
    h('4883c418 31c0 c3')
    L('wait.bad'); h('4883c418'); j('e9','bad')
    # open(edi host port, esi server) -> nonblocking fd or -1.
    L('open'); h('4154 4155 4156 4883ec20 4189fd 4189f6')
    h('b829000000 bf02000000 be01080800 31d2 0f05 85c0'); neg('open.bad')
    h('4189c4')
    h('48c7042400000000 48c744240800000000 66c704240200 4489e8 86e0 6689442402 c74424047f000001')
    h('4489e7 4889e6 ba10000000 4585f6'); nz('bind')
    h('b82a000000 0f05 4885c0'); z('open.good')
    h('4883f88d'); z('connect.wait') # -EINPROGRESS
    h('4883f8fc'); nz('open.close') # interrupted connect: verify SO_ERROR
    L('connect.wait'); h('4489e7 be04000000'); c('wait'); h('85c0'); nz('open.close')
    h('4489e7 be01000000 ba04000000 c744241000000000 c744241404000000 4c8d542410 4c8d442414 b837000000 0f05 4885c0'); nz('open.close')
    h('837c241000'); nz('open.close'); j('e9','open.good')
    L('bind'); h('b831000000 0f05 4885c0'); nz('open.close')
    h('b832000000 4489e7 be01000000 0f05 4885c0'); nz('open.close')
    L('open.good'); h('4489e0'); j('e9','open.ret')
    L('open.close'); h('b803000000 4489e7 0f05')
    L('open.bad'); h('b8ffffffff')
    L('open.ret'); h('4883c420 415e 415d 415c c3')
    # accept(edi listener) with deadline, accept4 SOCK_NONBLOCK|SOCK_CLOEXEC.
    L('accept'); h('4154 4189fc')
    L('accept.loop'); c('remaining'); h('4885c0'); neg('accept.bad')
    h('b820010000 4489e7 31f6 31d2 41ba00080800 0f05 4885c0'); j('0f89','accept.ret')
    h('4883f8fc'); z('accept.loop')
    h('4883f8f5'); nz('accept.bad')
    h('4489e7 be01000000'); c('wait'); h('85c0'); z('accept.loop')
    L('accept.bad'); h('b8ffffffff')
    L('accept.ret'); h('415c c3')
    # peer(edi fd): strictly kernel-reported IPv4 127.0.0.1, borrowed fd.
    # sockaddr_in on stack, socklen at +16. Reject syscall/error/shape/alias.
    L('peer'); h('4883ec18 c744241010000000 4889e6 488d542410 b834000000 0f05 4885c0'); nz('peer.bad')
    h('837c241010'); nz('peer.bad')
    h('66833c2402'); nz('peer.bad')
    h('817c24047f000001'); nz('peer.bad')
    h('4883c418 31c0 c3')
    L('peer.bad'); h('4883c418'); j('e9','bad')
    # Network exact spans and EOF, all sharing caller's absolute budget.
    L('fill'); h('31c9'); j('e9','span')
    L('send'); h('b901000000'); j('e9','span')
    L('eof'); h('ba01000000 b902000000')
    L('span'); h('4154 4155 4156 4157 55 4189fc 4989f5 4989d6 4189cf')
    L('span.loop'); c('remaining'); h('4885c0'); neg('span.bad')
    h('4d85f6'); z('span.good')
    h('4489e7 4c89ee 4c89f2 4183ff01'); z('span.send')
    h('31c0'); j('e9','span.sys')
    L('span.send'); h('b82c000000 41ba00400000 4531c0 4531c9')
    L('span.sys'); h('0f05 4885c0'); neg('span.error')
    h('4183ff02'); z('span.eof')
    h('4885c0'); z('span.bad')
    h('4901c5 4929c6'); j('e9','span.loop')
    L('span.eof'); h('4885c0'); nz('span.bad'); j('e9','span.check')
    L('span.error'); h('4883f8fc'); z('span.loop')
    h('4883f8f5'); nz('span.bad')
    h('4489e7 be01000000 4183ff01'); nz('span.wait')
    h('be04000000')
    L('span.wait'); c('wait'); h('85c0'); z('span.loop'); j('e9','span.bad')
    L('span.check'); c('remaining'); h('4885c0'); neg('span.bad')
    L('span.good'); h('31c0'); j('e9','span.ret')
    L('span.bad'); h('b8ffffffff')
    L('span.ret'); h('5d 415f 415e 415d 415c c3')
    # Local stdout is outside the network deadline (same R22-A contract).
    L('write'); h('4885d2'); z('ok')
    L('write.loop'); h('b801000000 0f05 4883f8fc'); z('write.loop')
    h('4885c0'); j('0f8e','bad'); h('4801c6 4829c2'); nz('write.loop'); j('e9','ok')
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

