"""Prepare or open a disposable R43-C offline desktop with the checked ATA page."""
from lab43c import fixture
import media43

if __name__=='__main__':
    with fixture():media43.main()
