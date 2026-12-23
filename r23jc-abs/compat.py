"""External differential matrix; no executable instruction generation."""
import csv,fcntl,os,runpy,signal,subprocess as sp,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23i/test.py'))
A,stage,rec,image=(T[k] for k in ('A','stage','rec','image'))
D=lambda c: b'active launch refused: '+c.encode()+b'\n'
COUNTS={}
def ok(k,v):
    assert v,k
    COUNTS[k]=COUNTS.get(k,0)+1

def main():
    baseline='--baseline' in sys.argv
    dest=R/'run'/('compat-baseline.csv' if baseline else 'compat-final.csv')
    with tempfile.TemporaryDirectory() as td,dest.open('w',newline='') as f:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700);s=stage(root)
        A.operate(root,'activate',0,s.name)
        state=root/A.STATE;good=state.read_bytes()
        data=t/'parent-sibling';data.mkdir(mode=0o700)
        journal=data/'versions.pzt';original=image([rec(1,{1:b'prior'})]);journal.write_bytes(original);journal.chmod(0o600)
        (t/'data-link').symlink_to(data);(t/'root-link').symlink_to(root)
        (t/'sub').mkdir()
        exes={'H':[sys.executable,R.parent/'r23h/launch.py'],'I':[R.parent/'r23i/launch-active'],'JA':[R.parent/'r23ja/launch-active'],'JB':[R.parent/'r23jb/launch-active']}
        if not baseline:exes['JC']=[R/'launch-active']
        w=csv.writer(f);w.writerow(('case','impl','status','stdout_bytes','stderr_bytes','expected_JC_status','expected_JC_diagnostic'))
        def case(label,gen='1',parent=root,storage=data,selector='store-check',args=None,status=0,diag='',state_override=None,stage_name=s.name,extra=(),inp=b''):
            state.write_bytes(good if state_override is None else state_override)
            pre=state.read_bytes()
            for impl,head in exes.items():
                tail=[parent,gen,stage_name,selector,*([storage] if args is None else args),*extra]
                p=sp.run([*head,*tail],cwd=t,input=inp,capture_output=True,timeout=15)
                w.writerow((label,impl,p.returncode,len(p.stdout),len(p.stderr),status,diag))
                ok('pointer and journal unchanged',state.read_bytes()==pre and journal.read_bytes()==original and not (data/'.pz-txn-pending').exists())
                if impl in ('JB','JC'):
                    ok('exact '+impl+' status/output/diagnostic '+label,(p.returncode,p.stdout,p.stderr)==(status,b'',D(diag) if diag else b''))
                if impl=='H' and status==0:
                    ok('accepted spelling agrees with H '+label,(p.returncode,p.stdout,p.stderr)==(0,b'',b''))
        for i,g in enumerate(('1','01','0001','+1','+0001',' 1 ','\t+0_0_1\r\n','0_1','0'*127+'1','\v1\f')):
            case(f'accepted-gen-{i}',gen=g)
        for i,g in enumerate(('', '0','+0','-1','++1','1_','_1','0__1','+ 1','1 0','1\t2','1.0','0x1','０１','١','\u00a01','0'*128+'1', b'\xff1','9223372036854775808','18446744073709551616')):
            case(f'refused-gen-{i}',gen=g,status=125,diag='invalid generation or stage')
        case('stale normalized',gen='+0_2',status=125,diag='committed identity or state')
        for i,p in enumerate(('parent','./parent','sub/../parent',str(root)+'/',str(root)+'/.')):
            case(f'relative-parent-{i}',parent=p)
        case('relative dot parent',parent='sub/../parent/.')
        case('prefix sibling',storage=data)
        case('storage dot traversal',storage=str(t/'sub')+'/../parent-sibling')
        for label,p in [('parent symlink','root-link'),('parent symlink dotdot','root-link/../parent'),('parent missing','missing'),('parent empty','')]:
            case(label,parent=p,status=125,diag='parent directory or lock')
        for label,p in [('storage symlink',t/'data-link'),('storage symlink dotdot',str(t/'data-link')+'/../parent-sibling'),('storage ancestor',t),('storage equal',root),('storage inside',s),('storage relative','parent-sibling'),('storage root','/'),('storage missing',t/'missing'),('storage proc magic','/proc/self/cwd')]:
            case(label,storage=p,status=125,diag='unsupported selector or storage path')
        case('bad selector',selector='private-argument-not-echoed',status=125,diag='unsupported selector or storage path')
        case('bad stage',stage_name='private-stage-not-echoed',status=125,diag='invalid generation or stage')
        case('extra argument',extra=('private-argument-not-echoed',),status=125,diag='unsupported selector or storage path')
        case('state noncanonical',gen='+01',state_override=good.replace(b'1,',b'01,'),status=125,diag='committed identity or state')
        case('state whitespace',gen='+01',state_override=good+b' ',status=125,diag='committed identity or state')
        maxg=2**63-1;maxstate=A.encode({'generation':maxg,'current':s.name,'previous':None})
        case('max generation',gen=str(maxg),state_override=maxstate)
        case('max normalized',gen=' +0_9_223_372_036_854_775_807 ',state_override=maxstate)
        case('max mismatch',gen=str(maxg-1),state_override=maxstate,status=125,diag='committed identity or state')
        case('target error passthrough',selector='store-get',inp=b'x',status=1)
        state.write_bytes(good)
        if not baseline:
            cmd=exes['JC']+[root,'1',s.name,'bad',data]
            p=sp.run(exes['JC'],capture_output=True,timeout=2)
            ok('usage diagnostic fixed',(p.returncode,p.stdout,p.stderr)==(125,b'',D('usage')))
            # Closed reader: default SIGPIPE restored by Popen, must still exit 125.
            rd,wr=os.pipe();os.close(rd)
            try:
                p=sp.run(cmd,stderr=wr,stdout=sp.PIPE,timeout=2)
                ok('broken stderr preserves status',p.returncode==125 and not p.stdout)
            finally:os.close(wr)
            rd,wr=os.pipe()
            try:
                flags=fcntl.fcntl(wr,fcntl.F_GETFL);fcntl.fcntl(wr,fcntl.F_SETFL,flags|os.O_NONBLOCK)
                try:
                    while True:os.write(wr,b'x'*4096)
                except BlockingIOError:pass
                fcntl.fcntl(wr,fcntl.F_SETFL,flags)
                p=sp.run(cmd,stderr=wr,stdout=sp.PIPE,timeout=2)
                ok('full stderr does not hang',p.returncode==125 and not p.stdout)
                ok('stderr flags unchanged',fcntl.fcntl(wr,fcntl.F_GETFL)==flags)
            finally:os.close(rd);os.close(wr)
            ok('final canonical state and journal',state.read_bytes()==good and journal.read_bytes()==original)
    print('TOTAL',sum(COUNTS.values()),'compatibility assertions', 'baseline' if baseline else 'final')
if __name__=='__main__':main()
