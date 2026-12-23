"""External packaging/orchestration: native signed admission and private staging."""
import argparse,array,hashlib,importlib.util,json,os,secrets,shutil,socket,stat,subprocess,sys,tarfile
from pathlib import Path,PurePosixPath
R=Path(__file__).resolve().parent.parent
ADMIT=R/'r23e/admit-release'; CONSUME=R/'r23e/consume-release'
PINS=(
 (10116,'313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f'),
 (41012,'d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f'),
 (4877,'467aa8a2784e2f769ce98f0af1f31524740b2cd83e75a44240a1d18fe923535d'),
 (3065,'a64cd8b59d5227157433d0abc47a5c5fe5a9a8237779fbc1183f409acb2c719a'))
TOOL_NAMES=('verify-profile','launch-static')
DIR_FLAGS=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC

class Refusal(Exception):pass
def require(cond,msg):
    if not cond:raise Refusal(msg)
def pin(data,i):
    size,digest=PINS[i]
    require(len(data)==size and hashlib.sha256(data).hexdigest()==digest,'artifact identity mismatch')
def _receive_one(sock):
    """Receive exactly one marker and one fd; reject ancillary truncation/extras."""
    sock.settimeout(5)
    fds=[]
    try:
        def recv():
            msg,anc,flags,_=sock.recvmsg(2,socket.CMSG_SPACE(4*16),socket.MSG_CMSG_CLOEXEC)
            valid=True
            for level,typ,data in anc:
                if (level,typ)!=(socket.SOL_SOCKET,socket.SCM_RIGHTS):valid=False;continue
                ints=array.array('i');width=ints.itemsize
                if len(data)%width:valid=False
                ints.frombytes(data[:len(data)//width*width]);fds.extend(ints)
            require(valid and not flags&(socket.MSG_CTRUNC|socket.MSG_TRUNC),'truncated or invalid ancillary data')
            return msg,anc
        msg,anc=recv()
        require(msg==b'Z' and len(anc)==1 and len(fds)==1,'invalid FD handoff')
        require(not os.get_inheritable(fds[0]),'received FD not CLOEXEC')
        msg,anc=recv()
        require(not msg and not anc and len(fds)==1,'extra handoff data')
        return fds.pop()
    finally:
        for fd in fds:os.close(fd)
def admit(record_fd):
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    with a,b:
        p=subprocess.run([ADMIT],stdin=record_fd,stdout=b,stderr=subprocess.PIPE,timeout=10,env={})
        b.close()
        require(p.returncode==0 and not p.stderr,'native admission refused')
        return _receive_one(a)
def artifacts(snapshot_fd):
    result=[]
    for i in range(4):
        p=subprocess.run([CONSUME,str(i)],stdin=snapshot_fd,capture_output=True,timeout=10,env={})
        require(p.returncode==0 and not p.stderr,'native consumer refused')
        pin(p.stdout,i)
        result.append(p.stdout)
    return tuple(result)
def verified_archive(catalog_bytes,archive_bytes):
    pin(catalog_bytes,0)
    # Exact independently signed catalog, never read R23-A's mutable profile.json.
    doc=json.loads(catalog_bytes)
    require(doc['profile']=='project-zero-sdk-lab' and doc['version']=='1.0.0','catalog version')
    entries={}
    for e in doc['entries']:
        path=e['path'];p=PurePosixPath(path)
        require(not p.is_absolute() and all(x not in ('','.','..') for x in path.split('/')) and str(p)==path,'catalog path')
        require(path!='profile.json' and path not in entries,'catalog duplicate')
        require(e['mode'] in (0o644,0o755) and 0<=e['size']<4*1024*1024,'catalog mode/size')
        entries[path]=e
    require(len(entries)==30,'catalog count')
    # A private module instance retains the original R23-A verify/canonical code.
    # Replace only its external catalog provider with the authenticated in-memory input.
    spec=importlib.util.spec_from_file_location('_pz_frozen_pack',R/'r23a/pack.py')
    pack=importlib.util.module_from_spec(spec);spec.loader.exec_module(pack)
    pack.catalog=lambda:(catalog_bytes,entries)
    files,modes=pack.verify(archive_bytes)
    require(len(files)==31 and files['profile.json']==catalog_bytes,'archive catalog mismatch')
    return files,modes
def parent_fd(parent):
    p=Path(os.path.abspath(parent))
    require(p.resolve(strict=True)==p,'parent path uses symlinks')
    fd=os.open(p,DIR_FLAGS)
    try:
        st=os.fstat(fd)
        require(st.st_uid==os.geteuid() and stat.S_IMODE(st.st_mode)==0o700,'parent must be owned mode 0700')
        return p,fd
    except BaseException:os.close(fd);raise
def mk_child(fd,name):
    os.mkdir(name,0o700,dir_fd=fd)
    # Correct restrictive umasks; parent and namespace trusted.
    os.chmod(name,0o700,dir_fd=fd)
    return os.open(name,DIR_FLAGS,dir_fd=fd)
def write_all(fd,data):
    view=memoryview(data)
    while view:
        n=os.write(fd,view)
        require(0<n<=len(view),'short write failed')
        view=view[n:]
def write_file(fd,name,data,mode):
    out=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd)
    try:write_all(out,data);os.fchmod(out,mode)
    finally:os.close(out)
def fill_profile(root,files,modes):
    for path,data in sorted(files.items()):
        parts=path.split('/')
        fd=os.dup(root)
        try:
            for part in parts[:-1]:
                try:child=mk_child(fd,part)
                except FileExistsError:child=os.open(part,DIR_FLAGS,dir_fd=fd)
                os.close(fd);fd=child
            write_file(fd,parts[-1],data,modes[path])
        finally:os.close(fd)
def check_tools(fd,expected):
    require(set(os.listdir(fd))==set(TOOL_NAMES),'unexpected tool entry')
    for name,data in zip(TOOL_NAMES,expected):
        s=os.stat(name,dir_fd=fd,follow_symlinks=False)
        require(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o755 and s.st_nlink==1 and s.st_size==len(data),'tool metadata mismatch')
        f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
        try:
            st=os.fstat(f)
            require((st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_nlink)==(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_nlink),'tool identity changed')
            with os.fdopen(os.dup(f),'rb') as stream:actual=stream.read(len(data)+1)
            require(actual==data,'tool readback mismatch')
        finally:os.close(f)
def verify_profile(root,code):
    pin(code,2)
    # Use the signed bytes, not a reopen of the extracted verifier path.
    fd=os.memfd_create('pz-stage-verifier',0x13) # CLOEXEC|ALLOW_SEALING|EXEC
    try:
        write_all(fd,code);os.fchmod(fd,0o500)
        import fcntl
        fcntl.fcntl(fd,1033,63)
        st=os.fstat(fd)
        require(fcntl.fcntl(fd,1034)==63 and stat.S_IMODE(st.st_mode)==0o500 and stat.S_ISREG(st.st_mode) and st.st_size==len(code),'verifier memfd metadata')
        require(os.pread(fd,len(code)+1,0)==code,'verifier seal readback')
        p=subprocess.run(['verify-profile','profile'],executable=f'/proc/self/fd/{fd}',cwd=f'/proc/self/fd/{root}',pass_fds=(fd,root),capture_output=True,timeout=10,env={})
        require((p.returncode,p.stdout,p.stderr)==(0,b'',b''),'native profile verification refused')
    finally:os.close(fd)
def stage_snapshot(snapshot_fd,parent):
    """Stage a previously received sealed FD. Consumer checks it independently."""
    path,pfd=parent_fd(parent)
    name=None;root=None
    try:
        catalog,archive,verifier,launcher=artifacts(snapshot_fd)
        files,modes=verified_archive(catalog,archive)
        require(shutil.rmtree.avoids_symlink_attacks,'fd-relative cleanup unavailable')
        # Exclusive generated staging name: never remove any preexisting entry.
        for _ in range(16):
            candidate='.pz-stage-'+secrets.token_hex(16)
            try:os.mkdir(candidate,0o700,dir_fd=pfd)
            except FileExistsError:continue
            name=candidate;break
        require(name is not None,'stage name collisions')
        os.chmod(name,0o700,dir_fd=pfd)
        root=os.open(name,DIR_FLAGS,dir_fd=pfd)
        fd=mk_child(root,'profile')
        try:fill_profile(fd,files,modes)
        finally:os.close(fd)
        fd=mk_child(root,'tools')
        try:
            for n,b in zip(TOOL_NAMES,(verifier,launcher)):write_file(fd,n,b,0o755)
            check_tools(fd,(verifier,launcher))
        finally:os.close(fd)
        require(set(os.listdir(root))=={'profile','tools'},'unexpected stage entry')
        verify_profile(root,verifier)
        result=path/name
        # Result path must still denote owned stage; parent/ancestors trusted stable.
        st=os.stat(result,follow_symlinks=False);s=os.fstat(root)
        require((st.st_dev,st.st_ino)==(s.st_dev,s.st_ino) and stat.S_IMODE(s.st_mode)==0o700,'stage identity changed')
        return result
    except BaseException:
        if name is not None:
            try:shutil.rmtree(name,dir_fd=pfd)
            except OSError as e:raise Refusal(f'stage cleanup failed: {name}') from e
        raise
    finally:
        if root is not None:os.close(root)
        os.close(pfd)
def stage(record_fd,parent):
    fd=admit(record_fd)
    try:return stage_snapshot(fd,parent)
    finally:os.close(fd)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parent');a=p.parse_args()
    try:result=stage(0,a.parent)
    except (Refusal,ValueError,OSError,EOFError,subprocess.SubprocessError,tarfile.TarError) as e:
        print(f'stage refused: {e}',file=sys.stderr);return 1
    print(result);return 0
if __name__=='__main__':sys.exit(main())
