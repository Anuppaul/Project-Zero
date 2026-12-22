"""Independent observer. Run in an isolated 1200x850 X11 session, not on a live desktop."""
import os, time, csv, tempfile, subprocess as sp, statistics as stats
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
hz = os.sysconf("SC_CLK_TCK")
def xd(*args):
    return sp.check_output(["xdotool",*args], timeout=12).decode().strip()
def snap():
    row = (proc/"stat").read_text().split(") ")[1].split()
    mem = dict((p[0], int(p[1])) for p in (line.split() for line in (proc/"smaps_rollup").read_text().splitlines()[1:]) if len(p)==3 and p[1].isnumeric())
    return (time.monotonic(), int(row[11])+int(row[12]), mem["Rss:"], mem["Pss:"], mem["Private_Dirty:"]+mem["Private_Clean:"])
with tempfile.TemporaryDirectory() as tmp, open('timings.csv','w') as file:
    log=csv.writer(file)
    log.writerow(['phase','run','seconds','cpu_ticks','rss_kib','pss_kib','private_kib'])
    env=dict(os.environ,XDG_DATA_HOME=tmp,G_DEBUG='fatal-warnings',NO_AT_BRIDGE='1',GSETTINGS_BACKEND='memory')
    print("CLK_TCK",hz)
    for exe in ('report','resources'):
        deps={Path(line.split('=>')[-1].split()[0]).resolve() for line in sp.check_output(['ldd','./'+exe],text=True).splitlines() if '/' in line}
        print(exe,Path(exe).stat().st_size,'bytes;',len(deps),'resolved files',sum(f.stat().st_size for f in deps),'bytes')
        times=[]
        for n in range(5):
            start=time.monotonic()
            p=sp.Popen(['./'+exe],env=env,stdout=sp.DEVNULL)
            try:
                if exe=='report':
                    if p.wait()!=0: raise RuntimeError('CLI')
                else:
                    w=xd('search','--sync','--onlyvisible','--pid',str(p.pid),'--name','Resources').splitlines()[0]
                elapsed=time.monotonic()-start
                times.append(elapsed)
                log.writerow([exe,n+1,elapsed,'','','',''])
                if exe=='resources' and n==4:
                    proc=Path('/proc')/str(p.pid)
                    xd('windowfocus',w)
                    for page,y in [('apps',85),('processes',130),('processor',190),('paused',190)]:
                        xd('mousemove','--window',w,'70',str(y),'click','1')
                        if page=='paused': xd('key','F6')
                        time.sleep(2)
                        a=snap()
                        samples=[]
                        for i in range(10):
                            time.sleep(1)
                            b=snap()
                            samples.append(b)
                            log.writerow([page,i+1,b[0]-a[0],b[1]-a[1],*b[2:]])
                        print(page,'seconds %.3f CPU one core %.2f%%'%(b[0]-a[0],100*(b[1]-a[1])/hz/(b[0]-a[0])),'median KiB RSS PSS private',*(stats.median(x[i] for x in samples) for i in (2,3,4)))
            finally:
                if p.poll() is None: p.terminate()
                p.wait()
        print(exe,'median ms %.3f'%(stats.median(times)*1000))
