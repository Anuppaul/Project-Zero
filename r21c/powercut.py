"""Opt-in disposable QEMU power-cut test. No host block devices are opened.

Requires qemu-system-x86_64, mkfs.ext4, Linux x86-64 kernel with built-in
virtio-pci/virtio-blk, devtmpfs, proc, ext4, initramfs and serial console,
and a static x86-64 BusyBox with sh/mount/grep/sleep/cmp/test/poweroff.
Guest userspace uses the lab's reviewed native binaries and matching host libc.
"""
import argparse,os,selectors,shutil,stat,subprocess as sp,tempfile,time
from pathlib import Path
from test import ROOT,rec,image,variant,STOP,CURRENT,PENDING
def archive(path,files):
    # newc: mode, ownership, sizes and alignment; no host device node creation.
    with path.open('wb') as out:
        def add(name,data=b'',mode=0o100755,major=0,minor=0):
            name=name.encode()+b'\0'
            fields=[1,mode,0,0,1,0,len(data),0,0,major,minor,len(name),0]
            out.write(b'070701'+b''.join(f'{x:08x}'.encode() for x in fields))
            out.write(name);out.write(b'\0'*(-out.tell()%4));out.write(data);out.write(b'\0'*(-out.tell()%4))
        for d in ('bin','dev','proc','sys','mnt','lib64','lib','lib/x86_64-linux-gnu'):add(d,mode=0o40755)
        add('dev/console',mode=0o20600,major=5,minor=1);add('dev/null',mode=0o20666,major=1,minor=3)
        for name,source in files.items():add(name,source if isinstance(source,bytes) else Path(source).read_bytes())
        add('TRAILER!!!',mode=0)
def guest_env(busybox):
    # Resolve actual mapped libc and interpreter from the native app.
    needed=sp.check_output(['ldd',ROOT/'commit'],text=True)
    libc=next(line.split('=>')[1].split()[0] for line in needed.splitlines() if 'libc.so.6 =>' in line)
    loader=Path('/lib64/ld-linux-x86-64.so.2')
    if not loader.is_file():raise RuntimeError('unsupported host interpreter')
    return {'bin/busybox':busybox,'lib64/ld-linux-x86-64.so.2':loader,
            'lib/x86_64-linux-gnu/libc.so.6':Path(libc)}
PRE='''#!/bin/busybox sh
set -eu
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t ext4 /dev/vda /mnt
'''
CUT=PRE+'''/bin/commit /mnt </delta &
p=$!
while ! /bin/busybox grep -q '^State:.*T (stopped)' /proc/$p/status; do
  /bin/busybox test -e /proc/$p/status || exit 1
  /bin/busybox sleep 0.01
done
echo PZ_CUT_READY
while true; do /bin/busybox sleep 1; done
'''
def recover_script(allow_old,allow_new,old_empty):
    return PRE+f'''
s=0
/bin/recover /mnt || s=$?
/bin/busybox test ! -e /mnt/{PENDING}
g=0
/bin/check /mnt || g=$?
if [ "$s" = 4 ] && [ "$g" = 4 ] && [ "{int(allow_old and old_empty)}" = 1 ]; then
  echo PZ_RECOVER_OLD
elif [ "$s" = 0 ] && [ "$g" = 0 ]; then
  /bin/snapshot /mnt >/actual
  if [ "{int(allow_old and not old_empty)}" = 1 ] && /bin/busybox cmp /actual /old; then
    echo PZ_RECOVER_OLD
  elif [ "{int(allow_new)}" = 1 ] && /bin/busybox cmp /actual /new; then
    echo PZ_RECOVER_NEW
  else
    echo PZ_RECOVER_BAD
  fi
else
  echo PZ_RECOVER_BAD
fi
while true; do /bin/busybox sleep 1; done
'''
def boot(qemu,kernel,initrd,disk,markers,log,timeout):
    cmd=[qemu,'-accel','tcg','-cpu','max','-m','256','-smp','1','-no-reboot',
         '-display','none','-serial','stdio','-monitor','none','-nic','none',
         '-kernel',str(kernel),'-initrd',str(initrd),'-append','console=ttyS0 rdinit=/init panic=-1',
         '-drive',f'file={disk},format=raw,if=virtio,cache=none,aio=threads']
    with sp.Popen(cmd,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT) as p,log.open('wb') as f:
        try:
            sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ)
            end=time.monotonic()+timeout;tail=b''
            while time.monotonic()<end:
                if not sel.select(max(0,end-time.monotonic())):break
                data=os.read(p.stdout.fileno(),65536)
                if not data:break
                f.write(data);f.flush();tail=(tail+data)[-131072:]
                for marker in markers:
                    if marker.encode() in tail:
                        # Hard VM process kill; no guest sync/shutdown.
                        p.kill();p.wait(timeout=10);return marker
            raise RuntimeError(f'VM failed to reach marker; see {log}')
        finally:
            if p.poll() is None:p.kill();p.wait(timeout=10)
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--kernel',type=Path,required=True);ap.add_argument('--busybox',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--timeout',type=int,default=120);a=ap.parse_args()
    qemu=shutil.which('qemu-system-x86_64');mkfs=shutil.which('mkfs.ext4')
    if not qemu or not mkfs:ap.error('QEMU and mkfs.ext4 required; no device tests run')
    if not a.kernel.is_file() or not a.busybox.is_file():ap.error('kernel and static BusyBox must be regular files')
    check=sp.check_output(['file',str(a.busybox)],text=True)
    if 'statically linked' not in check and 'static-pie linked' not in check:ap.error('BusyBox must be static')
    a.out.mkdir(parents=True,exist_ok=False)
    # Checkpoints tested in native process-kill harness; allowed states differ
    # for loss of VM writeback across rename before directory fsync.
    stages=[('before-file-sync','89DF /.dS 4885C0','/.dS',False,True,False),
      ('after-file-sync','89DF /.dS 4885C0','/.dS',True,True,False),
      ('before-rename','4489E7 /.dA 4885C0','/.dA',False,True,False),
      ('after-rename','4489E7 /.dA 4885C0','/.dA',True,True,True),
      ('before-dir-sync','4489E7 /.dS 4885C0 0F88%.vB','/.dS',False,True,True),
      ('after-dir-sync','4489E7 /.dS 4885C0 0F88%.vB','/.dS',True,False,True)]
    env=guest_env(a.busybox)
    with tempfile.TemporaryDirectory(prefix='pz-r21c-') as td:
        temp=Path(td)
        with (a.out/'results.csv').open('x') as results:
            results.write('checkpoint,initial_generation,observed\n');results.flush()
            for name,needle,call,after,allow_old,allow_new in stages:
                hook=call+' '+STOP if after else STOP+' '+call
                exe=variant(temp,name,needle,needle.replace(call,hook))
                for initial in (0,1):
                    case=f'{name}-{initial}';seed=temp/'seed';seed.mkdir()
                    old=[rec(1,{1:b'old',2:b'old'})] if initial else []
                    if old:(seed/CURRENT).write_bytes(image(old))
                    delta=rec(initial+1,{1:b'new',2:b'new'});new=image(old+[delta])
                    disk=temp/'disk.raw'
                    with disk.open('xb') as f:f.truncate(64*1024*1024)
                    sp.run([mkfs,'-q','-F','-d',seed,disk],check=True)
                    with disk.open('rb') as f:os.fsync(f.fileno())
                    initrd=temp/'init.cpio'
                    archive(initrd,{**env,'init':CUT.encode(),'bin/commit':exe,'delta':delta})
                    boot(qemu,a.kernel,initrd,disk,['PZ_CUT_READY'],a.out/(case+'-cut.log'),a.timeout)
                    archive(initrd,{**env,'init':recover_script(allow_old,allow_new,not initial).encode(),
                       'bin/recover':ROOT/'recover','bin/check':ROOT/'check','bin/snapshot':ROOT/'snapshot',
                       'old':image(old) if old else b'','new':new})
                    observed=boot(qemu,a.kernel,initrd,disk,['PZ_RECOVER_OLD','PZ_RECOVER_NEW','PZ_RECOVER_BAD'],a.out/(case+'-recover.log'),a.timeout)
                    results.write(f'{name},{initial},{observed}\n');results.flush()
                    if observed=='PZ_RECOVER_BAD':raise RuntimeError(f'invalid recovery: {case}')
                    shutil.rmtree(seed);disk.unlink()
if __name__=='__main__':main()
