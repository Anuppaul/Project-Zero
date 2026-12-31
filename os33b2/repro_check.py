"""Independent deterministic placement check with archived public inputs."""
from pathlib import Path
import json,hashlib
from layout import image
def run():
    f=json.loads(Path(__file__).with_name('public_fixtures.json').read_text());mod=bytes.fromhex(f['modulus'])
    for mode in ('cycle','reverse','close','fault','quarantine','stall','exit','reject_a','reject_b','no_launch'):
        a,x=image(mod,mode);b,y=image(mod,mode);assert a==b and x==y
        for case in f['cases']:
            for name in ('pa','pb'):assert bytes.fromhex(case[name]) not in a
        print(mode,len(a),hashlib.sha256(a).hexdigest(),'paired reproducible build, neither runtime package embedded')
if __name__=='__main__':run()
