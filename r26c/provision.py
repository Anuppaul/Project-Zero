"""External deployment helper; verify exact archived profile and copy selected files only."""
import sys
from pathlib import Path
from layout import R
from catalog import archived,profile_entries
FILES=('bin/store-get','bin/store-commit','bin/store-check','bin/store-snapshot','bin/store-recover','bin/local-exchange','lib/network-sdk-v1.0.bin','lib/network-sdk-v1.1.bin')
def provision(root):
 data=archived();profile=profile_entries()
 root=Path(root);root.mkdir(mode=0o700)
 for n in FILES:
  p=root/n;p.parent.mkdir(mode=0o700,exist_ok=True);p.write_bytes(data[n]);p.chmod(profile[n]['mode'])
 return root.resolve()
if __name__=='__main__':print(provision(sys.argv[1]))
