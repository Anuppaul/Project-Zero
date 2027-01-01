"""Ensure altered copies of the observations do not pass verification."""
from verify43h import verify,check,rows

if __name__=='__main__':
    files=verify()
    def reject(suite,old,new):
        text=files[suite]
        assert old in text and old!=new
        try:check(suite,text.replace(old,new,1))
        except AssertionError:print('REJECT',suite,old[:36])
        else:raise AssertionError(('unexpected evidence acceptance',suite,old))
    reject('minimum','TPM [','TPM-absent [')
    reject('plusone','GPT 131073 131040','GPT 131073 131039')
    reject('odd',rows(files['odd'],'GPT')[0].split()[3],'0')
    reject('large','PZ43:SECURE','PZ43:MISSING')
    reject('large','PZ43:DEGRADED','PZ43:MIRROR')
    reject('large','PASS signed install refused and Goals live','UNKNOWN')
    reject('eight','PROFILE 16777217','PROFILE 16777216')
    reject('eight','1623552, 13, 0, 0','1623552, 12, 0, 0')
    reject('eight',rows(files['eight'],'FRAME')[0],'0'*64)
    reject('power','262118, 16896','131039, 16896')
    reject('power','CUT publish (1024, 1, 512)','CUT publish (1024, 0, 1024)')
    reject('power','NV bound','NV ready')
    reject('power',rows(files['power'],'POLICY')[0].split()[2],'0'*64)
    reject('storage','covered 163847','covered 163846')
    reject('storage','success (1623552, 11, 0)','success (1623552, 10, 512)')
    reject('storage','readback (16896, 1, 0)','readback (16896, 0, 16896)')
    reject('deny','high-alias ready 4295163909 [] 0','high-alias ready 196613 [] 0')
    reject('deny','OTHER 196614','OTHER 196613')
    reject('deny',"spent-blank spent 196613 ['TRUSTED'] 0","spent-blank spent 196613 ['TRUSTED'] 512")
    reject('deny',rows(files['deny'],'PROFILE')[0].split()[2],'0'*32)
    reject('drill','ACTION prepare reject','ACTION prepare execute')
    reject('drill','REFUSED incorrect replacement size','NO SIZE CHECK')
    reject('drill','SELECT BootNext 43A7','SELECT BootNext 0004')
    reject('binding','stale-size-claim 393216 (0,','stale-size-claim 393216 (512,')
