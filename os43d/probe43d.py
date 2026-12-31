"""Use a paused machine, temporary TPM and QMP to check host capabilities."""
import argparse,json,os,subprocess,tempfile
from pathlib import Path
from lab43d import host,options

def check(accel,model):
    with tempfile.TemporaryDirectory() as td,host.vtpm.device(td) as (devices,fds):
        args=[os.environ['QEMU'],'-L',os.environ['QEMU_DATA'],'-machine',model+',accel=tcg',
              '-cpu','qemu64,+nx,+aes,+rdrand','-smp','2','-m','256','-S','-display','none',
              '-nodefaults','-nic','none','-qmp','stdio',
              '-drive','if=pflash,unit=0,format=raw,readonly=on,file='+os.environ['OVMF_CODE'],
              '-drive','if=pflash,unit=1,format=raw,snapshot=on,file='+os.environ['OVMF_VARS']]+devices
        args=options(args,accel)
        cmds=['qmp_capabilities','query-kvm','query-tpm','query-status','quit']
        query=''.join(json.dumps(dict(execute=cmd,id=i))+'\n' for i,cmd in enumerate(cmds))
        print('REQUEST',args[args.index('-machine')+1],args[args.index('-cpu')+1],flush=True)
        proc=subprocess.run(args,pass_fds=fds,input=query,text=True,capture_output=True,timeout=20)
        if proc.returncode:
            print('BLOCKED',model,accel,proc.returncode,proc.stderr.strip(),flush=True)
            return False
        rows=[json.loads(line) for line in proc.stdout.splitlines()]
        assert 'QMP' in rows[0] and not any('error' in item for item in rows)
        answers={cmds[row['id']]:row['return'] for row in rows if 'id' in row}
        assert set(answers)==set(cmds) and not answers['query-status']['running']
        host.vtpm.check(answers.__getitem__,accel,'tpm-tis')
        print('PASS',model,accel,answers['query-kvm'],flush=True)
        return True

def main():
    if not __debug__:raise RuntimeError('enable assertions')
    cli=argparse.ArgumentParser()
    cli.add_argument('--accel',choices=['tcg','kvm'],default='kvm')
    opts=cli.parse_args()
    env=host.vtpm.environment()
    for name in (os.environ['QEMU'],host.vtpm.SWTPM):
        print(subprocess.check_output([name,'--version'],text=True,env=env).splitlines()[0])
    print(subprocess.check_output([os.environ['QEMU'],'-accel','help'],text=True).strip())
    flags=next((l.split()[2:] for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('flags')),[])
    print('CPU',[(x,x in flags) for x in ('hypervisor','vmx','svm')])
    print('KVM device',Path('/dev/kvm').is_char_device(),'read-write',os.access('/dev/kvm',os.R_OK|os.W_OK))
    results=[check(opts.accel,m) for m in ('pc','q35')]
    if not all(results):raise SystemExit(2)
if __name__=='__main__':main()
