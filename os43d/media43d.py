"""Prepare or boot the R43-D disposable media with the inherited socketpair lab."""
from lab43d import platform
import media43

if __name__=='__main__':
    with platform('tcg'):
        media43.main()
