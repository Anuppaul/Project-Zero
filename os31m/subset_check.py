"""Actual VM test: nonsequential canonical-sector resume and foreign-byte refusal."""
import qualification as q
import provision_oracle as o
def run():
    claim=o.claimed_target()
    canonical=o.claimed_template()
    partial=bytearray(claim)
    order=o.planned_writes(claim)
    for i in (order[2],order[5]):
        off=i*o.CHUNK_BYTES
        partial[off:off+o.CHUNK_BYTES]=canonical[off:off+o.CHUNK_BYTES]
    for lba in (131071,0):
        off=lba*512;partial[off:off+512]=canonical[off:off+512]
    partial=bytes(partial)
    p=o.assert_partial(claim,partial)
    assert len(o.planned_writes(partial))<len(order)
    assert q.operation(partial)==o.canonical()
    print('PASS actual nonsequential exact-sector resume',p)
    bad=bytearray(partial);bad[90000*512+17]=1;bad=bytes(bad)
    assert q.operation(bad,False)==bad
    print('PASS actual partial-progress plus foreign-sector refusal; every byte unchanged')
if __name__=='__main__':run()
