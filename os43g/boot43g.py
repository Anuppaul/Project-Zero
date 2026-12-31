"""Request one firmware boot of the signed maintenance drive in a private VM."""
import sys,os,tempfile
from lab43g import contextlib,patch,subprocess,Path,code
sys.path.append(str(code.HERE.parent/'vm-lab/root/usr/lib/python3/dist-packages'))
from virt.firmware.efi.devpath import DevicePath
from virt.firmware.varstore.edk2 import Edk2VarStore

def choose(root):
    path=root/'vars.fd'
    store=Edk2VarStore(str(path))
    variables=store.get_varlist()
    if not {'PK','KEK','db'}.issubset(variables):
        raise ValueError('expected enrolled lab')
    index=0x43a7
    name='Boot43A7'
    previous={k:store.bytes_var(v) for k,v in variables.items()}
    device=DevicePath(code.ROOT+b'\x0d'+code.END)
    variables.set_boot_entry(index,'Project Zero Recovery',device)
    variables.set_boot_next(index)
    for key in (name,'BootNext'):
        if key in previous and store.bytes_var(variables[key])!=previous[key]:
            raise ValueError('conflicting lab boot selection')
    with tempfile.TemporaryDirectory(dir=root) as td:
        candidate=Path(td)/'selected.fd'
        store.write_varstore(str(candidate),variables)
        snapshot=Edk2VarStore(str(candidate)).get_varlist()
        actual={k:store.bytes_var(v) for k,v in snapshot.items()}
        assert actual=={k:store.bytes_var(v) for k,v in variables.items()}
        assert all(actual[k]==v for k,v in previous.items())
        os.replace(candidate,path)
    print('SELECT BootNext 43A7 existing variables verified',flush=True)

@contextlib.contextmanager
def maintenance():
    real=subprocess.Popen
    def select(args,**kw):
        if '-machine' in args and any('drive=spare,' in opt for opt in args):
            args=list(args)
            i=args.index('virtio-blk-pci,drive=spare,bootindex=1')
            args[i]+=',addr=0d'
            flash=next(s for s in args if s.startswith('if=pflash,unit=1,format=raw,file='))
            choose(Path(flash.split('file=')[1]).parent)
        return real(args,**kw)
    with patch.object(subprocess,'Popen',select):yield
