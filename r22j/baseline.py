"""Conventional Python reference lifecycle comparison only; no native code generation."""
import os,sys,stat,fcntl,hashlib,ctypes as C,errno
SIZE=6335
PIN0=bytes.fromhex('a6c3d2b09f394f52b06ba9b422c570506c627a3c4a6f06b2e84a8fb6da85d290')
PIN1=bytes.fromhex('f05bb7c70dd09cab494415b4d87d36ff6ea9ff3ed3e68e3370de33ef5a862cd6')
HEADER=bytes.fromhex('505a4e455453444b0100000000000000a0000000bf18000003000000050000000100000001000000a000000075100000020000000100000020110000ce0300000300000001000000f0140000cf0300000100000001000000a000000001000000020000000100000020110000020000000300000001000000a6110000020000000400000001000000f01400000300000005000000010000009a15000003000000')
HEADERS=(HEADER,HEADER[:12]+b'\1\0\0\0'+HEADER[16:])
class Reject(Exception):pass
def load(path,dirfd=None):
    try:
        fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=dirfd)
        try:
            s=os.fstat(fd)
            if not stat.S_ISREG(s.st_mode) or s.st_size!=SIZE:raise Reject()
            raw=bytearray()
            while len(raw)<SIZE:
                x=os.read(fd,SIZE-len(raw))
                if not x:raise Reject()
                raw.extend(x)
            if os.read(fd,1):raise Reject()
        finally:os.close(fd)
    except OSError as e:raise Reject() from e
    digest=hashlib.sha256(raw).digest()
    if digest not in (PIN0,PIN1):raise Reject()
    minor=(PIN0,PIN1).index(digest)
    if raw[:160]!=HEADERS[minor]:raise Reject()
    return bytes(raw),minor
def main(args):
    if len(args)!=3 or args[1] not in ('i','u','r'):return 1
    directory,op,source=args
    try:raw,minor=load(source)
    except Reject:return 3
    if minor!=int(op=='u'):return 3
    fd=None;stage=None;staged=False;committed=False
    try:
        fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:os.stat('active.pkg',dir_fd=fd,follow_symlinks=False);exists=True
        except FileNotFoundError:exists=False
        if op=='i':
            if exists:return 3
        else:
            if not exists:return 3
            try:_,current=load('active.pkg',fd)
            except Reject:return 3
            if current!=int(op=='r'):return 3
        try:os.unlink('stage.pkg',dir_fd=fd)
        except FileNotFoundError:pass
        stage=os.open('stage.pkg',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd);staged=True
        pos=0
        while pos<SIZE:
            n=os.write(stage,raw[pos:])
            if n<=0:raise OSError(errno.EIO,'short write')
            pos+=n
        os.fsync(stage);os.close(stage);stage=None
        try:staged_raw,staged_minor=load('stage.pkg',fd)
        except Reject:return 2
        if staged_minor!=minor or staged_raw!=raw:return 2
        # Equivalent same-directory renameat2 flags, including NOREPLACE for install.
        libc=C.CDLL(None,use_errno=True);rename=libc.renameat2
        rename.argtypes=[C.c_int,C.c_char_p,C.c_int,C.c_char_p,C.c_uint]
        if rename(fd,b'stage.pkg',fd,b'active.pkg',int(op=='i')):raise OSError(C.get_errno(),'renameat2')
        committed=True;staged=False
        os.fsync(fd)
        return 0
    except OSError:return 4 if committed else 2
    finally:
        if stage is not None:os.close(stage)
        if staged:
            try:os.unlink('stage.pkg',dir_fd=fd)
            except OSError:pass
        if fd is not None:os.close(fd)
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
