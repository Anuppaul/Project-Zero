"""Run the disposable QEMU/ext4 checkpoint test with the new static apps.
Optional --modules-version copies matching local kernel module dependencies
into the guest initramfs; a built-in-driver kernel needs no option.
"""
import argparse,gzip,lzma,shlex,shutil,subprocess as sp,sys
from pathlib import Path
from layout import ROOT,build
sys.path.insert(0,str(ROOT.parent/'r21c'))
import powercut as original
def variant(tmp,name,needle,replacement):
    src=(ROOT/'lib/txn.z').read_text()
    if src.count(needle)!=1:raise ValueError(f'checkpoint not unique: {name}')
    p=Path(tmp)/name;p.write_bytes(build('commit',src.replace(needle,replacement)));p.chmod(0o700);return p
def modules(version):
    """Get dependency order from host kmod, not from arbitrary guest data."""
    if not version:return {},''
    if not shutil.which('modprobe'):raise RuntimeError('kmod modprobe required for modular kernel')
    ordered=[]
    for mod in ('virtio_pci','virtio_blk','ext4'):
        lines=sp.check_output(['modprobe','--show-depends','--ignore-install','--set-version',version,mod],text=True).splitlines()
        for line in lines:
            args=shlex.split(line)
            if not args or args[0]=='builtin':continue
            if len(args)!=2 or args[0]!='insmod':raise RuntimeError('unexpected module dependency command: '+line)
            path=Path(args[1])
            if not path.is_file():raise RuntimeError('missing kernel module '+str(path))
            if path not in ordered:ordered.append(path)
    files={};script=''
    for i,p in enumerate(ordered):
        data=p.read_bytes()
        if p.suffix=='.zst':data=sp.check_output(['zstd','-d','-q','-c',p])
        elif p.suffix=='.xz':data=lzma.decompress(data)
        elif p.suffix=='.gz':data=gzip.decompress(data)
        if not data.startswith(b'\x7fELF'):raise RuntimeError('not a decoded ELF module: '+str(p))
        name=f'module{i}.ko';files[name]=data
        script+=f'/bin/busybox insmod /{name}\n'
    return files,script
def main():
    ap=argparse.ArgumentParser(add_help=False)
    ap.add_argument('--modules-version')
    opt,rest=ap.parse_known_args()
    if '--help' in rest or '-h' in rest:
        print('R21-C2 option: --modules-version VERSION (optional matching host kernel modules)')
        sys.argv=[sys.argv[0],*rest];original.main();return
    # Preserve original stage/outcome assertions and QEMU disposable disk runner.
    if not shutil.which('qemu-system-x86_64') or not shutil.which('mkfs.ext4'):
        raise SystemExit('BLOCKED: qemu-system-x86_64 and mkfs.ext4 required; no VM test executed')
    files,script=modules(opt.modules_version)
    mount='/bin/busybox mount -t ext4 /dev/vda /mnt'
    prior=original.recover_script
    original.CUT=original.CUT.replace(mount,script+mount)
    original.recover_script=lambda *args:prior(*args).replace(mount,script+mount)
    original.ROOT=ROOT;original.variant=variant
    original.guest_env=lambda busybox:{'bin/busybox':busybox,**files}
    sys.argv=[sys.argv[0],*rest];original.main()
if __name__=='__main__':main()
