"""Read-only R31-N artifact audit; regenerates and checks all nine modes.
External Python tooling only. No guest execution or compiler/assembler.
"""
import ast
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31l'))
import build_n
from release_media import make
from release_oracle import audit_manager_pe,audit_esp
from fixture_tool import verify

BASE='a2eaa35f9563226ae8e71ce8a89bc5af86f33d70'
# Blob object IDs independently fetched from GitHub connector at BASE;
# these are pinned public object IDs, not a live network query.
PINNED=('1baf621500dd6e693f78ac039d28a3123e08fdbc',
        '903222829582a9c773fdc4cb498b7617a76ef381')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def blob_sha(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()

def check():
    paths=(ROOT/'os31k/BOOTX64.EFI',ROOT/'os31l/RESIDENT-L.EFI')
    payloads=tuple(path.read_bytes() for path in paths)
    for path,payload,pin in zip(paths,payloads,PINNED):
        assert blob_sha(payload)==pin
        print('PASS pinned parent',BASE,str(path.relative_to(ROOT)),pin,sha(payload),flush=True)
    verify()
    fixtures=json.loads((HERE/'public_fixtures.json').read_text())
    assert set(fixtures)=={'format','root_modulus','release_moduli','release_signatures','trust_records','release_sha256'}
    assert len(bytes.fromhex(fixtures['root_modulus']))==256
    assert len(fixtures['release_moduli'])==2 and all(len(bytes.fromhex(x))==256 for x in fixtures['release_moduli'])
    assert len(fixtures['release_signatures'])==2 and all(len(bytes.fromhex(x))==256 for x in fixtures['release_signatures'])
    assert len(fixtures['trust_records'])==3 and all(len(bytes.fromhex(x))==512 for x in fixtures['trust_records'])
    manifest=json.loads((HERE/'build_manifest.json').read_text())
    operations=[(name,mode,None) for mode,name in enumerate(build_n.NAMES)]
    operations.extend((name,mode,mut) for name,(mode,mut) in build_n.VARIANTS.items())
    assert set(manifest)=={name for name,_,_ in operations}
    assert len(operations)==9
    for name,mode,mutation in operations:
        efi,labels=build_n.artifact(mode,mutation)
        assert not any(label.startswith('n_sign_') or label=='n_sign' for label in labels),name
        actual_efi=(HERE/(name+'.efi')).read_bytes()
        actual_gz=(HERE/(name+'.img.gz')).read_bytes()
        actual_disk=gzip.decompress(actual_gz)
        regenerated_disk=make(efi,deployment=mode==0)
        out=io.BytesIO()
        with gzip.GzipFile(filename='',mode='wb',fileobj=out,mtime=0,compresslevel=9) as stream:
            stream.write(regenerated_disk)
        assert efi==actual_efi and regenerated_disk==actual_disk and out.getvalue()==actual_gz,name
        assert audit_manager_pe(actual_efi,payloads)==sha(actual_efi)
        assert audit_esp(actual_disk,actual_efi,deployment=mode==0)==sha(actual_efi)
        pe=struct.unpack_from('<I',actual_efi,0x3c)[0]
        opt=pe+24
        # No PE import table; not merely a linker/assembler-produced executable.
        assert struct.unpack_from('<II',actual_efi,opt+112+8)==(0,0)
        assert manifest[name]==dict(efi_bytes=len(actual_efi),efi_sha256=sha(actual_efi),disk_sha256=sha(actual_disk),gzip_sha256=sha(actual_gz)),name
        print('PASS exact native PE, complete GPT/FAT image and reproducible gzip',name,sha(actual_efi),sha(actual_disk),flush=True)
    # Scan actual delivery files, not ephemeral process memory. Public RSA
    # fixtures above are checked structurally; PEM pattern scan additionally
    # ensures no conventional private-key files are accidentally shipped.
    pem=re.compile(rb'-----BEGIN (?:RSA |EC |ENCRYPTED |OPENSSH )?PRIVATE KEY-----')
    for path in sorted(HERE.iterdir()):
        if not path.is_file() or path.name=='repro_check.py':
            continue
        assert not pem.search(path.read_bytes()),path.name
        if path.suffix=='.py':
            tree=ast.parse(path.read_text(),filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node,(ast.Import,ast.ImportFrom)):
                    names=[a.name for a in node.names] if isinstance(node,ast.Import) else [node.module or '']
                    assert not any(x.split('.')[0] in {'keystone','llvmlite','asm','subprocess','cffi'} for x in names),path.name
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
                    assert node.func.attr not in {'system','popen','spawnl','spawnv','execl','execv'},path.name
    print('PASS fixture schema public-only, guest signer labels absent, zero PE imports, no PEM private keys or compiler/assembler process invocations in audited delivery sources',flush=True)
    print('PASS all nine regenerated media; bounded reproducibility and structural audit only',flush=True)

if __name__=='__main__':
    check()
