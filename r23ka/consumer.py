"""Independent unchanged native storage consumer through three manager generations."""
import runpy,subprocess as sp,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R/'test.py'))
A,stage,cmd,expected=(T[k] for k in ('A','stage','cmd','expected'))
rec,image=(T['T'][k] for k in ('rec','image'))
with tempfile.TemporaryDirectory() as d:
    root=Path(d)/'manager';root.mkdir(mode=0o700)
    data=Path(d)/'journal';data.mkdir(mode=0o700)
    a,b=[stage(root).name for _ in range(2)]
    journal=data/'versions.pzt'
    def launch(g,n,op,inp=b'',want=b''):
        p=sp.run([R.parent/'r23jc-abs/launch-active',root,str(g),n,'store-'+op,data],input=inp,capture_output=True,timeout=15)
        assert (p.returncode,p.stdout,p.stderr)==(0,want,b''),(p.returncode,p.stdout,p.stderr)
    r1=rec(1,{1:b'first native activation'})
    r2=rec(2,{1:b'replacement native activation',2:b'new'})
    for g,n,prior,records in [(0,a,None,[r1]),(1,b,a,[r1,r2])]:
        p=sp.run(cmd(root,g,n),capture_output=True,timeout=15)
        assert (p.returncode,p.stdout,p.stderr)==(0,expected(g+1,n,prior),b'')
        launch(g+1,n,'commit',records[-1]);launch(g+1,n,'snapshot',want=image(records))
        assert journal.read_bytes()==image(records)
        print('native activate, commit, snapshot and exact journal',g+1)
    assert A.operate(root,'rollback',2)==dict(generation=3,current=a,previous=None)
    launch(3,a,'check');launch(3,a,'snapshot',want=image([r1,r2]))
    assert journal.read_bytes()==image([r1,r2])
    print('external rollback and unchanged native check/snapshot exact journal at generation 3')
