"""External environment check; absence of a VM witness is not acceptance."""
import shutil,sys,os,json
from pathlib import Path
q=shutil.which('qemu-system-x86_64')
roots=[Path('/usr/share/OVMF'),Path('/usr/share/edk2/ovmf'),Path('/usr/share/qemu')]
firmware=sorted(str(p) for d in roots if d.is_dir() for p in d.glob('*') if any(w in p.name.lower() for w in ('ovmf','uefi','edk2')) and p.is_file())
data={'profile':'R31-A actual UEFI firmware acceptance', 'qemu_system_x86_64':q,'bochs':shutil.which('bochs'),'firmware_candidates':firmware,'dev_kvm_exists':Path('/dev/kvm').exists(),'host_native_test_is_firmware_boot':False,'actual_firmware_boot':'NOT_RUN','status':'READY_FOR_OWNER_TEST' if q and firmware else 'BLOCKED'}
print(json.dumps(data,indent=2));sys.exit(0 if q and firmware else 2)
