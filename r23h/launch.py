"""External active-stage integration for unchanged sealed native launcher."""
import argparse,fcntl,os,stat,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'r23g'))
import activate as A
S=A.S
require=S.require
STORAGE=frozenset('store-'+x for x in ('check','commit','get','recover','snapshot'))
VERSIONS={'1.0':'profile/lib/network-sdk-v1.0.bin','1.1':'profile/lib/network-sdk-v1.1.bin'}
TIMEOUT=10

def target_args(parent,selector,args):
    if selector in STORAGE:
        require(len(args)==1 and os.path.isabs(args[0]),'absolute storage directory required')
        data=Path(args[0]).resolve(strict=True)
        require(data.is_dir() and not data.is_relative_to(parent) and not parent.is_relative_to(data),
                'external storage directory required')
        return [str(data)]
    require(selector=='local-exchange' and len(args) in (1,2) and args[0] in VERSIONS
            and (len(args)==1 or args[1] in ('a','b','f')),'unsupported selector or arguments')
    return [VERSIONS[args[0]],*args[1:]]

def verified_tools(stage):
    require(set(os.listdir(stage))=={'profile','tools'},'stage namespace')
    tools=A.open_private(stage,'tools')
    try:
        require(set(os.listdir(tools))==set(S.TOOL_NAMES),'tools namespace')
        verifier=A.read_regular(tools,S.TOOL_NAMES[0],0o755,S.PINS[2][0])
        launcher=A.read_regular(tools,S.TOOL_NAMES[1],0o755,S.PINS[3][0])
        S.pin(verifier,2);S.pin(launcher,3)
    finally:os.close(tools)
    S.verify_profile(stage,verifier)
    return launcher

def seal_launcher(code):
    S.pin(code,3)
    fd=os.memfd_create('pz-active-launcher',0x13)
    try:
        S.write_all(fd,code);os.fchmod(fd,0o500)
        fcntl.fcntl(fd,1033,63)
        st=os.fstat(fd)
        require(fcntl.fcntl(fd,1034)==63 and stat.S_ISREG(st.st_mode)
                and stat.S_IMODE(st.st_mode)==0o500 and st.st_size==len(code),
                'sealed launcher metadata')
        require(os.pread(fd,len(code)+1,0)==code,'sealed launcher readback')
        return fd
    except BaseException:os.close(fd);raise

def checkpoint(_stage,_launcher):
    """No-op; external tests inspect seals and simulate source substitution."""

def launch(parent,expected,name,selector,args,**stdio):
    path,root=S.parent_fd(parent)
    try:
        fcntl.flock(root,fcntl.LOCK_SH)
        state=A.read_state(root)
        require(type(expected)==int and expected>=1 and A.name_ok(name)
                and state['generation']==expected and state['current']==name,'active identity conflict')
        argv=target_args(path,selector,args)
        stage=A.open_private(root,name)
        try:
            code=verified_tools(stage)
            fd=seal_launcher(code)
            try:
                checkpoint(stage,fd)
                result=subprocess.run(['launch-static','profile',selector,*argv],
                        executable=f'/proc/self/fd/{fd}',cwd=f'/proc/self/fd/{stage}',
                        pass_fds=(fd,stage),env={},timeout=TIMEOUT,**stdio)
                return result
            finally:os.close(fd)
        finally:os.close(stage)
    finally:os.close(root)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('parent');p.add_argument('generation',type=int);p.add_argument('stage')
    p.add_argument('selector');p.add_argument('arguments',nargs='+')
    a=p.parse_args()
    try:result=launch(a.parent,a.generation,a.stage,a.selector,a.arguments)
    except subprocess.TimeoutExpired:
        print('active launch timed out; target effects may be committed',file=sys.stderr);return 126
    except (S.Refusal,OSError,ValueError,UnicodeError,RecursionError,subprocess.SubprocessError) as e:
        print(f'active launch refused: {e}',file=sys.stderr);return 125
    return result.returncode if result.returncode>=0 else 128-result.returncode
if __name__=='__main__':sys.exit(main())
