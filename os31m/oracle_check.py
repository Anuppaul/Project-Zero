"""Independent host-oracle tests for provisioning and artifact validation."""
from pathlib import Path
import argparse
import tempfile
import subprocess
import sys

from provision_oracle import (SECTOR,SECTORS,DISK_BYTES,IDENTITY,OFFSET,ZERO,
    CLAIM_SECTOR,FINAL_SECTOR,CHUNK_BYTES,CHUNK_COUNT,canonical,claimed_target,
    claimed_template,preflight,planned_writes,expected_after_writes,
    assert_partial,assert_completed,assert_refused,assert_interrupted,
    assert_layout_ready,assert_unchanged,require,digest,read_image,
    audit_layout,audit_operation,audit_provision_pe,Refused)


def reject(func,*args,**kwargs):
    try:
        func(*args,**kwargs)
    except (AssertionError,Refused):
        return
    raise AssertionError(f'expected rejection: {func.__name__}')


def changed(data,off,byte):
    result=bytearray(data)
    result[off]=byte
    return bytes(result)


def run():
    final=canonical()
    print('PASS independently validated prior GPT/FAT canonical layout and virgin release:',audit_layout(final))
    fresh=claimed_target()
    model=preflight(fresh)
    require(model.present==0 and model.missing==model.required>0,'fresh claim model')
    order=planned_writes(fresh)
    require(order[-1]==0 and order[:-1]==tuple(sorted(order[:-1])),'primary header written last')
    print('PASS full-sector preflight and independently determined dirty chunks:',model,order)
    prev=fresh
    for n in range(1,len(order)+1):
        now=expected_after_writes(fresh,n)
        p=assert_partial(prev,now)
        require(p.present>preflight(prev).present,'canonical write made progress')
        require(planned_writes(now)==order[n:],'retry writes only remaining dirty chunks')
        prev=now
    assert_layout_ready(fresh,prev)
    require(assert_interrupted(fresh,prev)=='ready','provisional complete')
    published=expected_after_writes(fresh,len(order),published=True)
    assert_completed(fresh,published)
    require(assert_interrupted(fresh,published,publication_allowed=True)=='published','final publication')
    reject(assert_interrupted,fresh,published)
    print(f'PASS all {len(order)} exact write prefixes, dirty-write retry order, complete claim and publication')

    # Adversarial order: exact canonical chunks, not merely a sequential prefix.
    subset=bytearray(fresh)
    model_claim=claimed_template()
    for n in (order[2],order[-1]):
        off=n*CHUNK_BYTES; subset[off:off+CHUNK_BYTES]=model_claim[off:off+CHUNK_BYTES]
    subset=bytes(subset)
    require(preflight(subset).present>0,'nonsequential subset legal')
    require(planned_writes(subset)==tuple(i for i in order if i not in (order[2],order[-1])),'subset repair plan')
    reject(assert_partial,subset,fresh)
    reject(assert_layout_ready,fresh,subset)
    print('PASS exact out-of-order canonical subset admitted; regressed or incomplete layout rejected')

    invalids=(
        ('no marker',lambda:bytes(DISK_BYTES)),
        ('malformed marker',lambda:changed(fresh,OFFSET,0x51)),
        ('marker trailing data',lambda:changed(fresh,OFFSET+SECTOR-1,1)),
        ('MBR foreign byte',lambda:changed(fresh,113,1)),
        ('late foreign byte',lambda:changed(fresh,DISK_BYTES-1,1)),
        ('already published',lambda:published),
        ('early final marker',lambda:fresh[:OFFSET]+FINAL_SECTOR+fresh[OFFSET+SECTOR:]),
        ('too short',lambda:fresh[:-SECTOR]),
    )
    for name,produce in invalids:
        bad=produce()
        print('PASS exact no-change refusal',name,':',assert_refused(bad,bad))
    foreign=next(i for i in range(SECTOR,DISK_BYTES,SECTOR)
                 if i!=OFFSET and model_claim[i:i+SECTOR]==ZERO)
    bad=changed(subset,foreign,0xff)
    assert_refused(bad,bad)
    reject(assert_unchanged,fresh,bad)
    reject(assert_refused,bad,fresh)
    print('PASS nonzero formerly empty sector detected, no-write oracle catches mutation')
    print('PASS host oracle exact canonical identity SHA256',digest(published))


def audit(path):
    image=(path/'provision.efi').read_bytes()
    raw=read_image(path/'provision.img.gz')
    actual_claim=read_image(path/'claimed-target.img.gz')
    assert_unchanged(claimed_target(),actual_claim,'published claim image')
    sha,count=audit_provision_pe(image)
    require(audit_operation(raw,image)==sha,'operation EFI mismatch')
    print(f'PASS PE permissions/relocation, {count} unique embedded 512KiB chunks reconstruct exact 64MiB provisional template, full GPT/FAT boot path; EFI SHA256={sha}')
    print('PASS exact 64MiB disposable claim and operation media hashes:',digest(actual_claim),digest(raw))
    # Deliberate PE seed byte mutation must fail even though PE layout is intact.
    bad=bytearray(image);pe=int.from_bytes(bad[0x3c:0x40],'little');off=pe+24+240+40
    ro=int.from_bytes(bad[off+20:off+24],'little');bad[ro+SECTOR+8192]^=1
    reject(audit_provision_pe,bad)
    print('PASS independent PE oracle rejects embedded canonical template alteration')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--artifacts',type=Path,help='read independently built operation media; otherwise rebuild in temporary directory')
    a=p.parse_args()
    run()
    if a.artifacts:
        audit(a.artifacts)
    else:
        with tempfile.TemporaryDirectory(prefix='pzprov-oracle-') as temp:
            root=Path(__file__).resolve().parent
            subprocess.run([sys.executable,'-B',str(root/'build_provision.py'),temp],check=True)
            audit(Path(temp))
