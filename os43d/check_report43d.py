"""Independently replay a local result. Uses only the Python standard library."""
import argparse,hashlib,json,re,sys
from pathlib import Path
from journal43d import verify,DAY

def check(folder,accel,minimum):
    result=json.loads((folder/'report.json').read_bytes())
    def require(value,message):
        if not value:raise ValueError(message)
    require(result['status'] in ('COMPLETE_SHORT','COMPLETE_24H') and result['worker_exit']==0,'unfinished run')
    require(result['accel']==accel and result['requested_seconds']>=minimum,'wrong profile')
    for name in ('run.journal','worker.log'):
        with (folder/name).open('rb') as f:
            require(result[name+'_sha256']==hashlib.file_digest(f,'sha256').hexdigest(),name+' digest')
    with (folder/'run.journal').open('rb') as stream:
        metrics=verify(stream,accel,result['requested_seconds'])
    require(metrics==result['measurement'] and metrics['cpus']==result['cpus'],'measurement mismatch')
    day=metrics['status']=='DAY'
    require(result['status']==('COMPLETE_24H' if day else 'COMPLETE_SHORT'),'incorrect duration label')
    require(result['kvm_24h_verified'] is (day and accel=='kvm'),'incorrect KVM result')
    if day:
        for key in ('OVMF_CODE','OVMF_VARS','QEMU','SWTPM'):
            require(re.fullmatch('[0-9a-f]{64}',result['inputs_sha256'][key]),'missing host input digest')
    log=(folder/'worker.log').read_text()
    evidence=re.findall(r'^QMP (\w+) KVM enabled (\w+) TPM (.*)$',log,re.M)
    require(len(evidence)==metrics['samples']+2,'observation count')
    for mode,enabled,device in evidence:
        require(mode==accel and enabled==str(accel=='kvm') and "'model': 'tpm-tis'" in device
                and "'type': 'emulator'" in device and "'chardev': 'chrtpm'" in device,'accelerator or TPM')
    require(log.count('PZLIVE02 boot')==1 and 'SEED 1370624 '+metrics['efi'] in log,'guest identity')
    require('PASS '+accel+' uninterrupted seconds' in log and 'both disks and TPM indices' in log,'final receipt')
    require(metrics['chain'] in (folder/'report.md').read_text(),'report digest')
    return metrics

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('--minimum',type=int,default=DAY)
    cli.add_argument('--accel',choices=['tcg','kvm'],default='kvm')
    opts=cli.parse_args()
    try:
        if opts.minimum<=0:raise ValueError('positive minimum required')
        print(json.dumps(check(opts.folder,opts.accel,opts.minimum),sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError) as err:
        print('REJECT',err)
        return 2
    return 0
if __name__=='__main__':sys.exit(main())
