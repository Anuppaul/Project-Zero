"""Confirm that independently edited observations fail the evidence checks."""
from verify43g import verify,checks,rows

if __name__=='__main__':
    files=verify()
    def reject(suite,needle,replacement):
        raw=files[suite]
        assert needle in raw and needle!=replacement
        changed=raw.replace(needle,replacement,1)
        try:checks(suite,changed)
        except AssertionError:print('REJECT',suite,needle[:30])
        else:raise AssertionError(('unexpected acceptance',suite,needle))
    reject('main','1623552, 13, 0, 0','1623552, 12, 0, 0')
    reject('main','PZ43:SECURE','PZ43:MISSING')
    reject('main','PZ43:DEGRADED','PZ43:UNEXPECTED')
    reject('main','PZLIVE02','NO_BOOT')
    reject('main',rows(files['main'],'POLICY')[0].split()[3],'0'*64)
    reject('main',rows(files['main'],'FRAME')[0],'0'*64)
    reject('durable','1623552, 11, 0','1623552, 10, 512')
    reject('durable','(131039, 16896)','(131038, 16896)')
    reject('power','CUT publish (1024, 1, 512)','CUT publish (1024, 0, 1024)')
    reject('power','NV spent','NV bound')
    reject('deny','TPM []',"TPM [{'model':'tpm-tis','options':{'type':'emulator'}}]")
    reject('deny',"spent-blank spent ['TRUSTED'] 0","spent-blank spent ['TRUSTED'] 512")
    reject('fault','ERROR flush (512, 0, 512)','ERROR flush (512, 1, 0)')
    reject('fault','RESTAGE (524800, 1, 524288)','RESTAGE (524800, 0, 524800)')
    reject('drill','ACTION prepare reject','ACTION prepare execute')
    reject('drill','PASS complete replacement','UNCONFIRMED replacement')
    reject('boundary','SELECT BootNext 43A7','SELECT BootNext 0004')
    reject('boundary','DENY unpublished spent','DENY unpublished ready')
    reject('boundary','WINDOW ready (512, 1, 0)','WINDOW ready (512, 0, 512)')
    reject('authority',rows(files['authority'],'ADVANCE')[0].split()[-1],'0'*64)
    reject('authority','different-ticket foreign [] 0','different-ticket foreign [] 512')
