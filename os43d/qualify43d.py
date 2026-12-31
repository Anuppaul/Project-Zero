"""Supervise one disposable Linux QEMU experiment and publish a verified local result."""
import argparse,datetime,hashlib,json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
from journal43d import DAY,verify

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent

def environment():
    env=os.environ.copy()
    defaults={'QEMU':shutil.which('qemu-system-x86_64') or '',
              'SWTPM':shutil.which('swtpm') or str(ROOT/'vm-lab/root/usr/bin/swtpm'),
              'QEMU_DATA':'/usr/share/qemu','OVMF_CODE':'/usr/share/OVMF/OVMF_CODE_4M.fd',
              'OVMF_VARS':'/usr/share/OVMF/OVMF_VARS_4M.fd'}
    for name,default in defaults.items():
        value=env.get(name,default)
        if name in ('SWTPM','QEMU'):value=shutil.which(value) or value
        path=Path(value).resolve()
        if not (path.is_dir() if name=='QEMU_DATA' else path.is_file()):
            raise FileNotFoundError(f'set {name} to an installed path')
        env[name]=str(path)
    return env

def store(path,data):
    tmp=path.with_suffix(path.suffix+'.tmp')
    with tmp.open('w',encoding='utf-8') as fp:
        fp.write(data)
        fp.flush()
        os.fsync(fp.fileno())
    tmp.replace(path)

def stop(proc):
    # Only the private process group created for this worker.
    proc.terminate()
    try:proc.wait(timeout=12)
    except subprocess.TimeoutExpired:
        try:os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        proc.wait(timeout=10)
    # Reap any helper still in our private group after an abnormal exit.
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass

def run(opts,folder,record):
    try:
        env=environment()
    except FileNotFoundError:
        record['status']='BLOCKED'
        raise
    record['python']=sys.version.split()[0]
    record['inputs_sha256']={}
    for name in ('QEMU','SWTPM','OVMF_CODE','OVMF_VARS'):
        with open(env[name],'rb') as fp:
            record['inputs_sha256'][name]=hashlib.file_digest(fp,'sha256').hexdigest()
    journal=folder/'run.journal'
    cmd=[sys.executable,'-B','-u',str(HERE/'endurance43d.py'),'--accel',opts.accel,
         '--seconds',str(opts.seconds),'--cpus',str(opts.cpus),str(journal)]
    with (folder/'worker.log').open('xb') as log:
        child=subprocess.Popen(cmd,env=env,cwd=ROOT,start_new_session=True,
                               stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
        try:
            changed=time.monotonic()
            size=0
            records=0
            with_time=0
            while child.poll() is None:
                if journal.exists() and journal.stat().st_size>size:
                    with journal.open('rb') as fp:
                        fp.seek(size)
                        for line in fp:
                            if not line.endswith(b'\n'):break
                            row=json.loads(line.split(b' ',1)[1])
                            size+=len(line)
                            records+=1
                            changed=time.monotonic()
                            with_time=row.get('elapsed_ns',0)/1e9
                            store(folder/'progress.json',json.dumps(dict(latest=row,records=records,
                                percent=min(100,round(with_time*100/opts.seconds,3))),indent=2)+'\n')
                            print('PROGRESS',row['kind'],with_time,'of',opts.seconds,'seconds',flush=True)
                limit=120 if records>=2 else 300
                if time.monotonic()-changed>limit:raise TimeoutError(f'no new record for {limit} seconds')
                try:child.wait(timeout=2)
                except subprocess.TimeoutExpired:pass
        finally:
            if child.poll()!=0:stop(child)
    record['worker_exit']=child.returncode
    if child.returncode:
        if child.returncode==2 and not journal.exists():record['status']='BLOCKED'
        raise RuntimeError(f'worker exit {child.returncode}, see worker.log')
    with journal.open('rb') as stream:metrics=verify(stream,opts.accel,opts.seconds)
    if metrics['cpus']!=opts.cpus:raise ValueError('CPU count changed')
    if metrics['status']=='DAY' and opts.seconds<DAY:raise ValueError('day profile required')
    record['measurement']=metrics
    record['status']='COMPLETE_24H' if metrics['status']=='DAY' else 'COMPLETE_SHORT'
    record['kvm_24h_verified']=metrics['status']=='DAY' and opts.accel=='kvm'

def report(folder,record):
    for name in ('run.journal','worker.log'):
        path=folder/name
        if path.exists():
            with path.open('rb') as fp:record[name+'_sha256']=hashlib.file_digest(fp,'sha256').hexdigest()
    record['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    lines=['# R43-D endurance report','',f"**{record['status']}** · {record['accel']} · {record['cpus']} vCPUs",
           '',f"Requested {record['requested_seconds']:,} seconds. KVM 24-hour verification flag is {record['kvm_24h_verified']}.",
           '', 'Physical hardware and production release are outside this VM test.']
    if 'measurement' in record:
        m=record['measurement']
        lines+=['',f"Measured {m['elapsed']:.3f} s across {m['cycles']:,} cycles, {m['edits']:,} edits, {m['frames']:,} new frames and {m['restarts']:,} compositor restarts.",
                '',f"Largest sample gap {m['max_sample_gap']:.3f} s. Slowest cycle {m['worst']:.3f} s. Both OS disks, both TPM indices and the final screen matched.",
                '','| Process | CPU seconds | Average CPU % | Peak sampled RSS MiB | Peak threads | Peak FDs |',
                '| --- | ---: | ---: | ---: | ---: | ---: |']
        for proc,item in m['resources'].items():
            lines.append(f"| {proc} | {item['cpu_seconds']:.2f} | {item['avg_cpu_percent']:.2f} | {item['peak_rss_bytes']/1048576:.2f} | {item['peak_threads']} | {item['peak_fds']} |")
        lines+=['','CPU percentages use one logical processor as 100%.',
                '',f"Minimum free space was {m['min_free_bytes']['lab_free']/1048576:.1f} MiB in the VM directory and {m['min_free_bytes']['output_free']/1048576:.1f} MiB in the report directory.",
                '',f"Final journal digest `{m['chain']}`."]
    else:lines+=['',record.get('error','See worker.log.')]
    store(folder/'report.md','\n'.join(lines)+'\n')
    store(folder/'report.json',json.dumps(record,sort_keys=True,indent=2)+'\n')
    store(folder/'progress.json',json.dumps({'status':record['status'],'report':'report.json'},indent=2)+'\n')

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('output',type=Path)
    cli.add_argument('--seconds',type=int,default=DAY)
    cli.add_argument('--cpus',type=int,choices=[1,2,4,8],default=2)
    cli.add_argument('--accel',choices=['tcg','kvm'],default='kvm')
    opts=cli.parse_args()
    if opts.seconds<1:cli.error('positive duration required')
    folder=opts.output.absolute()
    os.umask(0o077)
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    record=dict(status='FAILED',kvm_24h_verified=False,requested_seconds=opts.seconds,
                accel=opts.accel,cpus=opts.cpus,started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    def interrupted(signum,frame):raise KeyboardInterrupt('supervisor interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    try:run(opts,folder,record)
    except (Exception,KeyboardInterrupt) as err:
        record['error']=f'{type(err).__name__} {err}'
        print(record['error'],file=sys.stderr)
    report(folder,record)
    print(record['status'],folder/'report.json',flush=True)
    return 0 if record['status'].startswith('COMPLETE_') else 2
if __name__=='__main__':sys.exit(main())
