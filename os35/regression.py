"""Existing signed R34 application workloads under the R35 resident."""
from lab import *
if __name__=='__main__':
    with profile():
        t.suite(int(sys.argv[1]),'--short' in sys.argv)
