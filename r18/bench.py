"""Run on a private X11 display with an empty data directory."""
import csv, sys, time, tempfile, subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'r17'))
from scale import population, window, xdo, mem, ROOT
from native import stamp

def typing():
    for q in ['pz17-00','resources','unknown-pz17']*2:
        xdo('key','ctrl+a','BackSpace')
        xdo('type','--delay',100,q)
        time.sleep(.9)

def churn():
    for _ in range(3):
        with population(12):
            time.sleep(1.35)
        time.sleep(1.35)

def run(out, probe):
    out.mkdir(parents=True,exist_ok=True)
    mode='trace' if probe else 'paired'
    with population(256) as check, (out/(mode+'.csv')).open('x') as f, tempfile.TemporaryDirectory() as tmp:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('pair build phase visible_ms cpu_ns wall_ns cpu_pct rss_kib pss_kib'.split())
        for i in range(2 if probe else 4):
            for rev in (['r16','r18'] if i%2==0 else ['r18','r16']):
                name=f'{mode}-{i}-{rev}'
                exe=ROOT/rev/'resources'
                if probe:
                    exe=Path(tmp)/'resources'
                    exe.write_bytes(subprocess.check_output(['bash',here/'build.sh','control' if rev=='r16' else 'probe']))
                    exe.chmod(0o700)
                print(name,flush=True)
                with (out/(name+'.log')).open('xb') as log, tempfile.TemporaryFile() as data, window(exe,log,data) as (p,w,start):
                    xdo('mousemove','--window',w,70,130,'click',1)
                    time.sleep(2)
                    def phase(label,action):
                        check()
                        c,t=stamp(p.pid)
                        action()
                        d,u=stamp(p.pid)
                        check()
                        writer.writerow([i,rev,label,start,d-c,u-t,100*(d-c)/(u-t),*mem(p.pid)])
                        f.flush()
                    if not probe:
                        phase('churn',churn)
                    xdo('key','ctrl+f')
                    time.sleep(.7)
                    phase('typing',typing)
                    if probe:
                        xdo('key','F6')
                        time.sleep(.4)
                        for q in ['Pz17-00','PZ17-','unknown-pz17','']:
                            xdo('key','ctrl+a','BackSpace')
                            if q:
                                xdo('type','--delay',0,q)
                            time.sleep(.45)
                        xdo('key','F6')
                        time.sleep(4.2)
                        data.seek(0)
                        (out/(name+'.csv')).write_bytes(data.read())
if __name__=='__main__':
    run(Path(sys.argv[1]),sys.argv[2]=='trace')
