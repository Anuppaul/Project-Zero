"""External X11 driver. Only use on an isolated, disposable display."""
from pathlib import Path
import csv,sys,subprocess as sp,tempfile,time
from concurrent.futures import ThreadPoolExecutor
from threading import Event
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'r17'))
from scale import population,window,xdo
from native import stamp
out=Path(sys.argv[1])
out.mkdir(exist_ok=True)
def turnover(stop):
    cycles=0
    while not stop.is_set():
        with population(12):
            cycles+=1
            stop.wait(.95)
        stop.wait(1.25)
    return cycles
with population(256) as check,tempfile.TemporaryDirectory() as tmp,(out/'windows.csv').open('x') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow('round build delay cycles cpu_ns wall_ns'.split())
    for i in range(2):
        for rev in (['r18','r19b'] if not i else ['r19b','r18']):
            if len(sys.argv)>2:
                exe=Path(tmp)/'resources'
                exe.write_bytes(sp.check_output(['bash',here/'build.sh','control' if rev=='r18' else 'probe']))
                exe.chmod(0o700)
            else:
                exe=here.parent/rev/"resources"
            with tempfile.TemporaryFile() as log,tempfile.TemporaryFile() as data,window(exe,log,data) as (p,w,_):
                xdo('mousemove','--window',w,70,130,'click',1)
                time.sleep(1.5)
                xdo('key','ctrl+f')
                time.sleep(.5)
                for delay in ([40,320] if not i else [320,40]):
                    print(i,rev,delay,flush=True)
                    check()
                    stop=Event()
                    with ThreadPoolExecutor(1) as pool:
                        job=pool.submit(turnover,stop)
                        try:
                            c,t=stamp(p.pid)
                            for q in ['Pz17-00','unknown','']:
                                xdo('key','ctrl+a','BackSpace')
                                if q:
                                    xdo('type','--delay',delay,q)
                                time.sleep(.65)
                            d,u=stamp(p.pid)
                        finally:
                            stop.set()
                        wr.writerow([i,rev,delay,job.result(),d-c,u-t])
                        f.flush()
                    check()
                    time.sleep(.5)
                if len(sys.argv)==2: continue
                data.seek(0)
                (out/f'{i}-{rev}.csv').write_bytes(data.read())
