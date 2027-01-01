"""Standalone guest image layout. All session scratch is relative to RBP."""
from pathlib import Path
import sys,struct,importlib.util
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os44e'))
import native44e as previous
from native44e import Bytes,d,q,CTX,SCAN,patch,base
import secure39
spec=importlib.util.spec_from_file_location('crypto31n',HERE.parent/'os31n/crypto.py')
crypto=importlib.util.module_from_spec(spec)
spec.loader.exec_module(crypto)
# TLS session ranges in the browser's private NX scan arena.
TIME,NAME,PATH,MODE,ERROR,SP=0x1000,0x1010,0x3a00,0x10d0,0x10d4,0x10d8
DIGEST,SIG,MOD,HELLO,SRAND,CKEY,SKEY,NONCE=0x2400,0x2500,0x2700,0x2900,0x2b00,0x2c00,0x2d00,0x2e00
PLAIN,RECORD,TRANSCRIPT,QUEUE,HTTP=0x4000,0x9000,0xe000,0x16000,0x20000
WORK=CTX+SCAN
