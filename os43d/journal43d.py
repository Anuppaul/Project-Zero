"""Independent reader for a single continuous run. No VM or lab imports."""
import argparse,gzip,hashlib,json,re,sys
from pathlib import Path

DAY=86400
NS=10**9
class Incomplete(ValueError):pass

def verify(lines,accel,seconds=DAY,partial=False):
    if seconds<1 or accel not in ('tcg','kvm'):raise ValueError('bad required profile')
    previous='00'*32
    last_time=0
    last_elapsed=0
    cycles=0
    samples=0
    worst=0
    final=None
    def require(test,reason):
        if not test:raise ValueError(f'record {index}: {reason}')
    def digest(value):return isinstance(value,str) and bool(re.fullmatch('[0-9a-f]{64}',value))
    peaks={}
    min_free={}
    max_gap=0
    def resources(r):
        for drive in ('output_free','lab_free'):
            require(r[drive]>0,'out of space')
            min_free[drive]=min(min_free.get(drive,r[drive]),r[drive])
        processes=('qemu','swtpm','observer')
        require(len({r[label]['pid'] for label in processes})==3,'process identities overlap')
        for label in processes:
            item=r[label]
            require(item['pid']>0 and item['threads']>0 and item['fds']>0 and item['rss_bytes']>0,'invalid process metrics')
            if label not in peaks:
                peaks[label]=dict(pid=item['pid'],start=item['start'],first_cpu=item['cpu_ns'],
                                  prior_cpu=item['cpu_ns'],rss_bytes=0,threads=0,fds=0)
            m=peaks[label]
            require((item['pid'],item['start'])==(m['pid'],m['start']),'process changed')
            require(item['cpu_ns']>=m['prior_cpu'],'CPU time regressed')
            m['prior_cpu']=item['cpu_ns']
            for field in ('threads','rss_bytes','fds'):m[field]=max(m[field],item[field])
        require(abs(r['sleep_ns']-start['resources']['sleep_ns'])<NS,'host suspended')
    for index,line in enumerate(lines):
        require(line.endswith(b'\n') and final is None,'torn record or trailing data')
        stamp,raw=line[:-1].split(b' ',1)
        actual=hashlib.sha256(bytes.fromhex(previous)+raw).hexdigest()
        require(stamp==actual.encode(),'chain mismatch')
        previous=actual
        row=json.loads(raw)
        require(row['seq']==index and row['mono_ns']>last_time,'sequence or time regression')
        last_time=row['mono_ns']
        kind=row['kind']
        if index==0:
            require(kind=='seed' and len(row['disks'])==2 and len(set(row['disks']))==2,'media seed')
            require(all(digest(x) for x in row['disks']+[row['efi'],row['release']]),'hash')
            seed=row
        elif index==1:
            require(kind=='begin' and row['accel']==accel and row['seconds']>=seconds,'profile')
            require(row['cpus'] in (1,2,4,8) and row['pid']>0 and row['generation']==1,'guest')
            start=row
            require(row['tpm']=='tpm-tis' and row['pid']==row['resources']['qemu']['pid'],'TPM or QEMU identity')
            require(len(row['threads'])==len(set(row['threads']))==row['cpus'] and digest(row['catalog']) and digest(row['screen']),'start checks')
            resources(row['resources'])
            mark=bytes.fromhex(row['receipt'])
            require(len(mark)==32 and mark[:8]==b'PZLIVE02','receipt')
            beat,frames=row['beat'],row['frames']
        elif kind=='sample':
            resources(row['resources'])
            elapsed=row['elapsed_ns']
            max_gap=max(max_gap,elapsed-last_elapsed)
            require(0<elapsed-last_elapsed<90*NS,'sample gap')
            require(0<=last_time-start['mono_ns']-elapsed<15*NS,'monotonic interval')
            require(row['cycles']>cycles and row['edits']==2*row['cycles'],'edit count')
            require(row['restarts']==start['restarts']+(row['cycles']+9)//10,'restart count')
            require(row['frames']-frames>=row['edits']-2*cycles and row['beat']!=beat,'frame or heartbeat stalled')
            require(0<row['worst_ns']<90*NS and row['worst_ns']>=worst,'cycle latency')
            cycles,beat,frames,worst=row['cycles'],row['beat'],row['frames'],row['worst_ns']
            last_elapsed=elapsed
            samples+=1
        elif kind=='end':
            require(samples and row['elapsed_ns']==last_elapsed and row['cycles']==cycles,'final sample')
            require(last_elapsed>=start['seconds']*NS,'duration')
            require(last_time-start['mono_ns']>=last_elapsed,'monotonic duration')
            require(row['disks']==seed['disks'] and row['release']==seed['release'],'media or TPM change')
            require(row['catalog']==start['catalog'] and row['screen']==start['screen'],'catalog or screen changed')
            final=row
        else:raise ValueError(f'record {index}: {kind}')
    if not samples:raise Incomplete('no complete sample')
    if final is None and not partial:raise Incomplete('no final disk and TPM verification')
    metrics={}
    for key,p in peaks.items():
        cpu=p['prior_cpu']-p['first_cpu']
        metrics[key]=dict(cpu_seconds=cpu/NS,avg_cpu_percent=round(cpu*100/last_elapsed,2),
                          peak_rss_bytes=p['rss_bytes'],peak_threads=p['threads'],peak_fds=p['fds'])
    return dict(status=('INCOMPLETE' if final is None else ('DAY' if start['seconds']>=DAY else 'SHORT')),
                accel=accel,cpus=start['cpus'],elapsed=last_elapsed/NS,samples=samples,
                cycles=cycles,edits=2*cycles,restarts=(cycles+9)//10,frames=frames-start['frames'],
                worst=worst/NS,chain=previous,resources=metrics,min_free_bytes=min_free,
                max_sample_gap=max_gap/NS,qemu=start['qemu_version'],tpm=start['tpm'],
                efi=seed['efi'],start_utc_ns=start['utc_ns'],last_utc_ns=row['utc_ns'])

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('journal',type=Path)
    cli.add_argument('--accel',choices=['tcg','kvm'],default='kvm')
    cli.add_argument('--minimum',type=int,default=DAY)
    cli.add_argument('--progress',action='store_true')
    args=cli.parse_args()
    try:
        reader=gzip.open if args.journal.suffix=='.gz' else open
        with reader(args.journal,'rb') as f:result=verify(f,args.accel,args.minimum,args.progress)
    except Incomplete as err:
        print('INCOMPLETE',err)
        return 3
    except (ValueError,KeyError,TypeError,OverflowError,OSError,EOFError) as err:
        print('REJECT',err)
        return 2
    print(json.dumps(result,sort_keys=True))
    return 3 if result['status']=='INCOMPLETE' else 0
if __name__=='__main__':sys.exit(main())
