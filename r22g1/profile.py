"""Trace only diagnostic syscall counts and duration; never use trace timings as throughput."""
import pathlib,sys,tempfile,concurrent.futures,re,csv,os
from bench import b,exe,R
def main(out,cd):
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    fx=b.fixtures()
    rows=[]
    with tempfile.TemporaryDirectory() as d,concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        for name in ('native','16k','64k'):
            for n,m in ((1,'large'),(16,'large')):
                for repeat in range(2):
                    trace=pathlib.Path(d)/'trace';wrap=pathlib.Path(d)/'wrap'
                    wrap.write_text('#!/bin/sh\nexec strace -qq -s 0 -T -e trace=read,sendto,poll,shutdown,clock_gettime -o "'+str(trace)+'" "'+str(exe(name,cd))+'" "$@"\n');wrap.chmod(0o755)
                    b.exe=lambda build,cd:wrap
                    b.transaction(name,fx[n,m],cd,pool)
                    calls={}
                    for line in trace.read_text().splitlines():
                        match=re.match(r'(\w+)\((.*?)\).*<([0-9.]+)>$',line)
                        if not match:continue
                        call,args,duration=match.groups()
                        if call=='read':call='source_read' if args.startswith('0,') else 'peer_read'
                        count,seconds=calls.get(call,(0,0.))
                        calls[call]=(count+1,seconds+float(duration))
                    for call,(count,seconds) in sorted(calls.items()):rows.append((name,n,repeat,call,count,f'{seconds:.6f}'))
    with open(out,'w') as f:
        w=csv.writer(f);w.writerow(('build','sessions','repeat','syscall','count','traced_syscall_seconds'));w.writerows(rows)
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
