"""Native inspector, actual publisher peer, and external rehearsal qualification."""
import importlib.util, json, os, pathlib, shutil, socket, stat, struct, subprocess as sp, sys, tempfile
import rehearse as R
B=R.B
spec=importlib.util.spec_from_file_location('ah_test',R.ROOT/'r28ah/test.py')
H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
def check(ok,msg):
    if not ok:raise AssertionError(msg)
def refused(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('unexpected acceptance')
def child(s,d):
    with socket.socket(fileno=s) as sock,R.publisher() as pub,B.pinned(('bundle',)) as images:
        obs=R.session(pub,images['bundle'],sock,d,b'')
        print(obs['status'])
def main():
    with R.publisher() as pub,B.pinned(('bundle',)) as images:
        check(os.pread(pub,30000,0)==R.PUB.read_bytes(),'sealed native image mismatch')
        print('sealed native publisher and inspector')
        ins=images['bundle']
        cases=[
          (R.EXPECTED,[]),
          ([(0,0,0),(0,5,0),(0,5,0)],[1,2,3]),
          (R.EXPECTED[:2],[3]),
          (R.EXPECTED+[(0,0,0)],[4]),
          ([R.EXPECTED[1],R.EXPECTED[0],R.EXPECTED[2]],[1,2]),
          ([],[1,2,3]),
          ([R.EXPECTED[0],(1,10001,1),(0,0,0)]*1040,list(range(4,3121))),
        ]
        for i,(rows,indices) in enumerate(cases):
            raw=H.expected(rows,'summary')
            result=R.diagnose(raw,ins)
            check(result['actual_rows']==rows,'row extraction')
            check([d['row'] for d in result['differences']]==indices,'row diagnosis')
            check(result['status']==('REHEARSAL_MISMATCH' if indices else 'REHEARSAL_EXACT'),'strict diagnostic status')
            print('native-validated row diagnostic',i)
        good=H.expected(R.EXPECTED,'summary')
        for raw in (b'',good+b'x',good[:-1],H.expected(R.EXPECTED,'profile'),good[:150]+bytes([good[150]^1])+good[151:],good[:-1]+bytes([good[-1]^1])):
            refused(lambda raw=raw:R.diagnose(raw,ins))
        print('six malformed, wrong-mode or corrupted bundles refused')
    for exact in (False,True):peer(exact)
    cli()
    print("NO PHYSICAL ACCEPTANCE; PRODUCTION NOT_ACCEPTED")
def cli():
    env=os.environ.copy();env.pop('DISPLAY',None)
    cmd=[sys.executable,'-B',str(R.ROOT/'r28cp/rehearse.py')]
    before=set(R.ROOT.glob('owner-rehearsal-*'))
    p=sp.run(cmd,env=env,capture_output=True,timeout=10)
    check(p.returncode==0 and set(R.ROOT.glob('owner-rehearsal-*'))==before,'instructions-only no side effects')
    p=sp.run(cmd+['--interactive'],env=env,capture_output=True,timeout=10)
    links=[pathlib.Path(x.removeprefix('Private packet: ')) for x in p.stdout.decode().splitlines() if x.startswith('Private packet: ')]
    check(len(links)==2 and links[0]==links[1] and links[0].parent==R.ROOT and links[0].name.startswith('owner-rehearsal-') and links[0] not in before,'new private packet path')
    path=links[0]
    try:
        obs=json.loads((path/'rehearsal.json').read_bytes())
        check(p.returncode==3 and obs['status']=='BLOCKED' and not obs['acceptance'] and not obs['physical_witness'],'no DISPLAY blocked')
        check({x.name for x in path.iterdir()}=={'rehearsal.json'} and stat.S_IMODE(path.stat().st_mode)==0o700 and stat.S_IMODE((path/'rehearsal.json').stat().st_mode)==0o600,'private metadata only')
        print('instructions-only no packet; actual no DISPLAY blocked, stable private metadata path')
    finally:shutil.rmtree(path)
def peer(exact):
    # Real native publisher, deterministic protocol peer; not a physical display.
    with tempfile.TemporaryDirectory() as tmp:
        dest=pathlib.Path(tmp);fd=B.privdir(dest)
        a,b=socket.socketpair()
        a.settimeout(10)
        with a,b:
            p=sp.Popen([sys.executable,'-B',__file__,'child',str(b.fileno()),str(fd)],pass_fds=(b.fileno(),fd),stdout=sp.PIPE,stderr=sp.PIPE)
            b.close()
            try:
                if exact:
                    P=H.D.P
                    check(P.take(a,12)==bytes.fromhex('6c000b000000000000000000'),'setup request')
                    P.fragment(a,P.setup());check(P.req(a)[0]==16,'atom')
                    a.sendall(P.reply(1,value=80));check(P.req(a)[0]==16,'atom')
                    a.sendall(P.reply(2,value=81))
                    check([P.req(a)[0] for _ in range(9)]==[1,18,18,18,18,45,55,8,101],'map requests')
                    mapping=bytearray(248*4);struct.pack_into('<I',mapping,(36-8)*4,0xff0d)
                    P.fragment(a,P.reply(11,1,248)+mapping)
                    def focused_draw():
                        xs=P.draw(a);check(P.req(a)[0]==67,'focus ring');return xs
                    def click(x=255,y=302):
                        H.E.click(a,x,y);focused_draw()
                    focus=bytearray(32);focus[0]=9;struct.pack_into('<I',focus,4,0x200001);a.sendall(focus);focused_draw()
                    click(435,94);click()
                    click(435,154)
                    key=bytearray(32);key[:2]=bytes([2,36]);struct.pack_into('<I',key,12,0x200001);struct.pack_into('<H',key,28,1)
                    a.sendall(key);focused_draw()
                    click(435,214);click()
                    click(80,302);click()
                else:
                    H.D.setup(a)
                    H.E.action(a)
                    for _ in range(5):H.E.action(a,435,154,b'Export writes')
                    H.E.action(a);H.E.action(a)
                H.D.wm(a)
                out,err=p.communicate(timeout=15)
                check((p.returncode,out,err)==(0,b'REHEARSAL_EXACT\n' if exact else b'REHEARSAL_MISMATCH\n',b''),str((p.returncode,out,err)))
                raw,_=B.read(fd,'summary.bundle',66320)
                with B.pinned(('bundle',)) as images:
                    result=R.diagnose(raw,images['bundle'])
                    check(result['actual_rows']==(R.EXPECTED if exact else [(0,0,0),(0,5,0),(0,5,0)]),'native captured row mismatch')
                check(sorted(x.name for x in dest.iterdir())==['summary.bundle'],'unexpected publication')
                print('actual native publisher '+('exact mouse and Shift+Enter sequence' if exact else 'reported mismatch pattern; exact rows retained')+'; simulated peer only')
            finally:
                if p.poll() is None:p.kill();p.wait()
                os.close(fd)
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='child':child(int(sys.argv[2]),int(sys.argv[3]))
    else:main()
