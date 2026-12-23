"""External lab activation of R23-F stages; no new native instructions."""
import argparse,fcntl,json,os,re,stat,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'r23f'))
import stage as S

STATE='.pz-active'; PENDING='.pz-active.pending'
NAME=re.compile(r'\.pz-stage-[0-9a-f]{32}\Z')
MAX_GENERATION=(1<<63)-1
EMPTY={'generation':0,'current':None,'previous':None}
require=S.require

def name_ok(name):
    return isinstance(name,str) and NAME.fullmatch(name) is not None

def encode(state):
    return (json.dumps(state,sort_keys=True,separators=(',',':'))+'\n').encode('ascii')

def decode(data):
    state=json.loads(data)
    require(type(state)==dict and set(state)==set(EMPTY),'state fields')
    g,c,p=state['generation'],state['current'],state['previous']
    require(type(g)==int and 1<=g<=MAX_GENERATION and name_ok(c)
            and (p is None or name_ok(p) and p!=c and g>=2),'state values')
    require(encode(state)==data,'noncanonical state')
    return state

def read_regular(root,name,mode,cap):
    # Type check before opening potentially special files; stable trusted namespace.
    st=os.stat(name,dir_fd=root,follow_symlinks=False)
    require(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==mode
            and st.st_uid==os.geteuid() and st.st_nlink==1 and st.st_size<=cap,'file metadata')
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=root)
    try:
        s=os.fstat(fd)
        require((s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size)==
                (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_nlink,st.st_size),'file changed')
        with os.fdopen(os.dup(fd),'rb') as f:data=f.read(cap+1)
        require(len(data)==s.st_size,'file size changed')
        return data
    finally:os.close(fd)

def read_state(root):
    try:data=read_regular(root,STATE,0o600,512)
    except FileNotFoundError:return dict(EMPTY)
    return decode(data)

def open_private(root,name):
    fd=os.open(name,S.DIR_FLAGS,dir_fd=root)
    try:
        s=os.fstat(fd)
        require(s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==0o700,'directory metadata')
        return fd
    except BaseException:os.close(fd);raise

def verify_stage(root,name):
    require(name_ok(name),'invalid stage name')
    fd=open_private(root,name)
    try:
        require(set(os.listdir(fd))=={'profile','tools'},'stage namespace')
        tools=open_private(fd,'tools')
        try:
            require(set(os.listdir(tools))==set(S.TOOL_NAMES),'tools namespace')
            verifier=read_regular(tools,S.TOOL_NAMES[0],0o755,S.PINS[2][0])
            launcher=read_regular(tools,S.TOOL_NAMES[1],0o755,S.PINS[3][0])
            S.pin(verifier,2);S.pin(launcher,3)
        finally:os.close(tools)
        S.verify_profile(fd,verifier)
    finally:os.close(fd)

def discard_pending(root):
    try:s=os.stat(PENDING,dir_fd=root,follow_symlinks=False)
    except FileNotFoundError:return
    # Only the reserved scratch regular file is ours; refuse suspicious entries.
    # A restrictive umask or a crash before fchmod can leave mode 000.
    require(stat.S_ISREG(s.st_mode) and s.st_uid==os.geteuid() and s.st_nlink==1
            and stat.S_IMODE(s.st_mode)&~0o600==0 and s.st_size<=512,'unsafe pending entry')
    os.unlink(PENDING,dir_fd=root)
    os.fsync(root)

def checkpoint(_phase):
    """No-op in production lab CLI; external tests replace for fault injection."""

def commit(root,state):
    fd=os.open(PENDING,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=root)
    try:
        checkpoint('created')
        os.fchmod(fd,0o600)
        S.write_all(fd,encode(state))
        checkpoint('written')
        os.fsync(fd)
        checkpoint('file-synced')
    finally:os.close(fd)
    # One namespace transition for both references and generation.
    os.replace(PENDING,STATE,src_dir_fd=root,dst_dir_fd=root)
    checkpoint('renamed')
    os.fsync(root)
    checkpoint('directory-synced')

def operate(parent,operation,expected=None,candidate=None):
    _,root=S.parent_fd(parent)
    try:
        fcntl.flock(root,fcntl.LOCK_EX)
        require(operation in ('status','recover','activate','rollback'),'unknown operation')
        state=read_state(root)
        if operation in ('status','recover'):
            if state['current'] is not None:verify_stage(root,state['current'])
            if operation=='recover':discard_pending(root)
            return state
        require(type(expected)==int and state['generation']==expected,'generation conflict')
        require(expected<MAX_GENERATION,'generation exhausted')
        if operation=='activate':
            require(name_ok(candidate) and candidate!=state['current'],'invalid or already active stage')
            if state['current'] is not None:verify_stage(root,state['current'])
            verify_stage(root,candidate)
            new={'generation':expected+1,'current':candidate,'previous':state['current']}
        else:
            require(state['previous'] is not None,'no previous stage')
            verify_stage(root,state['previous'])
            new={'generation':expected+1,'current':state['previous'],'previous':None}
        discard_pending(root)
        commit(root,new)
        return new
    finally:os.close(root)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parent')
    s=p.add_subparsers(dest='op',required=True)
    for op in ('status','recover'):s.add_parser(op)
    a=s.add_parser('activate');a.add_argument('expected',type=int);a.add_argument('candidate')
    a=s.add_parser('rollback');a.add_argument('expected',type=int)
    args=p.parse_args()
    try:result=operate(args.parent,args.op,getattr(args,'expected',None),getattr(args,'candidate',None))
    except (S.Refusal,OSError,ValueError,UnicodeError,RecursionError,subprocess.SubprocessError) as e:
        print(f'activation refused or acknowledgement uncertain: {e}',file=sys.stderr);return 1
    sys.stdout.buffer.write(encode(result));return 0
if __name__=='__main__':sys.exit(main())
