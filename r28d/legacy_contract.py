"""Frozen legacy wire schema and text only; no code expansion."""
LIMIT = 1048576
VERSION = 'PZ-BGF/1'
TARGET = 'linux-x86_64-elf'
RULES = """For Project Zero binary requests call pz_contract first. Design every
byte including headers, data and offsets yourself. Submit a complete manifest
to pz_validate. Only on an explicit request to save, use pz_save with the
validated digest. Never execute the artifact. Report validation separately
from functional testing. If you cannot produce valid bytes report the failure."""
SCHEMA = {
    'type':'object', 'additionalProperties':False,
    'properties':{
        'version':{'type':'string','enum':[VERSION]},
        'target':{'type':'string','enum':[TARGET]},
        'size':{'type':'integer','minimum':64,'maximum':LIMIT},
        'records':{'type':'array','minItems':1,'maxItems':8192,
                   'items':{'type':'string','maxLength':2*LIMIT+1,
                            'pattern':r'^(h([0-9a-f]{2})+|z[1-9][0-9]{0,6}|c[1-9][0-9]{0,6},[1-9][0-9]{0,6})$'}}},
    'required':['version','target','size','records']}

def contract():
    return dict(instructions=RULES, schema=SCHEMA,
                encoding='h + lowercase hex, zN zero bytes, cD,N copy N bytes from distance D with overlap. Decimal counts. No source, labels or macros.')

