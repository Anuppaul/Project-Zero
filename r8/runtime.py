"""Run the three reviewed test artifacts on an isolated virtual display."""
import csv,json,os,subprocess,statistics,tempfile,time
from pathlib import Path
import lab
os.chdir(lab.ROOT)
def clock():return time.perf_counter_ns()
with tempfile.TemporaryDirectory() as home:
    os.environ.update(HOME=home,XDG_DATA_HOME=home+'/data',XDG_CONFIG_HOME=home+'/config',XDG_CACHE_HOME=home+'/cache',GSETTINGS_BACKEND='memory',NO_AT_BRIDGE='1')
    rows=[]
    for i in range(11):
        apps=['todo','todo.export','reference']
        for app in apps[i%3:]+apps[:i%3]:
            start=clock()
            p=subprocess.Popen(['./'+app])
            try:
                w=subprocess.check_output(['xdotool','search','--sync','--onlyvisible','--name','PZ-004'],timeout=6).splitlines()[0]
                elapsed=(clock()-start)/1e6
                time.sleep(.45)
                stat=Path('/proc/%d/status'%p.pid).read_text()
                rss=int(stat.split('VmRSS:')[1].split()[0])
                subprocess.run(['xdotool','windowfocus',w,'key','ctrl+q'],check=True)
                assert p.wait(timeout=3)==0
                if i:rows.append([i,app,elapsed,rss])
            finally:
                if p.poll() is None:p.kill();p.wait()
    with open('startup.csv','w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['round','app','visible_ms','rss_kib'])
        writer.writerows(rows)
    for app in apps:
        print(app,'median visible ms and RSS KiB',*[statistics.median(r[k] for r in rows if r[1]==app) for k in [2,3]])
    data=Path('todo.json').read_bytes()
    times=[]
    for i in range(31):
        start=clock()
        blob,elf=lab.build(json.loads(data))
        Path(home,'result').write_bytes(elf)
        if i:times.append((clock()-start)/1e6)
    print('warm JSON to verified output median ms',statistics.median(times))
    Path('verified.csv').write_text('round,elapsed_ms\n'+''.join(f'{i},{v}\n' for i,v in enumerate(times,1)))
