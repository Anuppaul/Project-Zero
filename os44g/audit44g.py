"""Repeat the R44-E layout and codec comparisons on the v7 signed code."""
from application44g import program,patch
import audit44e as regression
import sign44g
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    with patch.object(regression,'sign44e',sign44g),patch.object(regression,'program',program):
        n=regression.native()
        regression.boxes(n)
        regression.geometry(n)
        regression.codecs(n)
        regression.compare(n)
        regression.bench(n)
