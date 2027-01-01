"""Repeat the R44-E layout and codec comparisons on the v6 signed code."""
from application44f import program,patch
import audit44e as regression
import sign44f
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    with patch.object(regression,'sign44e',sign44f),patch.object(regression,'program',program):
        n=regression.native()
        regression.boxes(n)
        regression.geometry(n)
        regression.codecs(n)
        regression.compare(n)
        regression.bench(n)
