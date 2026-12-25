"""PZIRP01 fixed byte-form dictionary; external packing only.
Each entry: literal prefix, uninterpreted middle byte count, literal suffix.
IDs are ordered, permanent within version 1. First matching form wins."""
from pathlib import Path
R=Path(__file__).resolve().parent
FORMS=[
 # MOV r64, imm64 with explicit upper four bytes zero (no inferred value).
 ('48b8',4,'00000000'),('48bb',4,'00000000'),('48bf',4,'00000000'),('48be',4,'00000000'),
 # MOV r32, imm32 exact high three bytes zero.
 ('41b8',1,'000000'),('41b9',1,'000000'),('41ba',1,'000000'),('41bb',1,'000000'),
 ('b8',1,'000000'),('b9',1,'000000'),('ba',1,'000000'),('bb',1,'000000'),('be',1,'000000'),('bf',1,'000000'),('bd',1,'000000'),
 # Literal immediate and relative displacement bytes remain exactly supplied.
 ('0f84',4,''),('0f85',4,''),('0f82',4,''),('0f83',4,''),('0f87',4,''),('0f86',4,''),('0f88',4,''),('0f8e',4,''),
 ('4883ec',1,''),('4883c4',1,''),('4883f8',1,''),('4883fb',1,''),('4883fe',1,''),
 ('4881ec',4,''),('4881c4',4,''),
 ('4885c0',0,''),('4885d2',0,''),('4885ff',0,''),('4885f6',0,''),
 ('4889e7',0,''),('4889e6',0,''),('4889df',0,''),('4889de',0,''),('4889f7',0,''),('4889fe',0,''),
 ('4531c0',0,''),('4531c9',0,''),('4531d2',0,''),('4531db',0,''),
 ('31c0',0,''),('31ff',0,''),('31f6',0,''),('31d2',0,''),('31c9',0,''),
 ('85c0',0,''),('85d2',0,''),('0f05',0,''),('f3a4',0,''),('f3a6',0,''),
]
FORMS=[(bytes.fromhex(p),m,bytes.fromhex(s)) for p,m,s in FORMS]
assert len(FORMS)<240 and len(set(FORMS))==len(FORMS)
def table():
 return b''.join(bytes([len(p),m,len(s),len(p)+m+len(s)])+p.ljust(8,b'\0')+s.ljust(8,b'\0')+b'\0'*4 for p,m,s in FORMS)
