"""Independent CLI acceptance and failure-path tests."""
import os,sys,subprocess as sp,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'r20'))
from test import test
test([root/'crc',root/'stats'])
for app in ['crc','stats','abi','entry']:
    expected=sp.check_output(['bash',root/'build.sh',app])
    assert expected==(root/app).read_bytes()
for app in ['crc','stats','abi']:
    assert (root/app).read_bytes()[4096:]==(root.parent/'r20'/app).read_bytes()[4096:]
assert sp.check_output([root/'zero-cli','--contract'])==(root/'contract.txt').read_bytes()
assert sp.run([root/'abi'],input=b'x').returncode==0
assert sp.run([root/'abi'],input=b'').returncode==1
assert sp.run([root/'entry','abcde']).returncode==0
assert sp.run([root/'entry','abcd']).returncode==1
assert sp.run([root/'entry']).returncode==1
print('Byte reproduction, unchanged payloads, argc/argv/state/import table, multi-import ABI, native fixture PASS')
invalid=[b'',b':E GZ',b':E E9%Z',b':A 31C0C3',b'-Wwindow; :E 31C0C3',b':E 31C0C3 |<interface/>',(root.parent/'r10/tally.z').read_bytes(),b':E 31C0C3 '+b' '*1048576]
for data in invalid:
    p=sp.run([root/'zero-cli'],input=data,capture_output=True)
    assert p.returncode==2 and not p.stdout,(data[:50],p.returncode,len(p.stdout))
print(len(invalid),'malformed/GUI/oversize rejections PASS')
with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/'app'
    for data in [b'+Ppz_no_symbol_20b; :E 31C0C3',b'+Pgtk_init_check; :E 31C0C3',b'+Psqlite3_open; :E 31C0C3']:
        exe.write_bytes(sp.check_output([root/'zero-cli'],input=data))
        exe.chmod(0o700)
        p=sp.run([exe],capture_output=True)
        assert p.returncode==3 and not p.stdout and p.stderr==b'PZ CLI: startup failure\n',p
    # Tampered GUI mode is rejected by the new runtime startup, not just SDK.
    data=bytearray((root/'crc').read_bytes())
    data[0x1004]=1
    exe.write_bytes(data)
    p=sp.run([exe],input=b'',capture_output=True)
    assert p.returncode==3 and not p.stdout
print('3 unresolved import rejections and tampered GUI mode rejection PASS')
for app in ['crc','stats','abi','entry']:
    dynamic=sp.check_output(['readelf','-d',root/app],text=True)
    assert [l.split('[')[1].split(']')[0] for l in dynamic.splitlines() if '(NEEDED)' in l]==['libc.so.6']
    assert 'gtk' not in sp.check_output(['ldd',root/app],text=True)
    assert 'sqlite' not in sp.check_output(['ldd',root/app],text=True)
print('4 ELF dependency checks PASS')
