"""Map audited IDs to their running tests, not just static app membership."""
import csv,sys
from pathlib import Path
from hashlib import sha256
from test_text import records,pinned,CAT
here=Path(__file__).resolve().parent
rows=records(pinned(here/'expanded.pzc',CAT))
tests={}
def cover(first,last,path):
    for i in range(first,last+1):
        assert i not in tests
        tests[i]=path
for a,b,s in [(1,5,'historical_early'),(100,132,'historical_early'),(133,144,'fonts'),
              (145,168,'lines'),(169,174,'fonts'),(175,176,'lines'),(177,182,'fonts'),
              (183,185,'lines'),(186,208,'bidi'),(209,224,'widgets'),(290,292,'text')]:
    cover(a,b,'r30s/test_'+s+'.py')
cover(225,240,'r30gk/test.py')
cover(241,246,'r30gk/network_test.py')
for a,b,s in [(247,250,'database'),(257,260,'workers'),(267,270,'media'),(277,279,'display'),(287,287,'textinput')]:
    cover(a,b,'r30next/test_'+s+'.py')
cover(288,289,'r30r/test_move.py')
assert set(tests)==set(rows)
with (here/'audit/applications.tsv').open() as f:apps=list(csv.reader(f,delimiter='\t'))[1:]
with (here/'audit/components.tsv').open() as f:comp=list(csv.DictReader(f,delimiter='\t'))
assert [int(c['id']) for c in comp]==list(rows)
print('id\tcomponent\tbytes\tsha256\tverification\tsuite\tdirect_app_selections_or_embeds')
for c in comp:
    i,v,raw,alignment,kind=rows[int(c['id'])]
    assert (here.parent/tests[i]).is_file()
    used=[a[0] for a in apps if str(i) in a[4].split(',')]
    print(i,c['component'],len(raw),sha256(raw).hexdigest(),'data' if kind else 'native',tests[i],','.join(used),sep='\t')
