# R23-K-H — native private stage creation

Read one signed lab record from stdin, authorized owned 0700 directory FD3; output new stage basename after independent verification. No active stage publication. [ABI](ABI.md) · [Research report](../research/R23-K-H.md).

Example from repository root using the external public laboratory fixture (not production signing):

```sh
mkdir -m 700 /tmp/pz-stage-demo
python3 -c 'import sys; sys.path.insert(0,"r23d"); from oracle import packet; sys.stdout.buffer.write(packet())' > /tmp/pz-sdk-lab.record
./r23kh/stage-native 3</tmp/pz-stage-demo </tmp/pz-sdk-lab.record
./r23kh/verify.sh
```

The output basename is relative to the authorized parent, not a path for arbitrary caller selection. See `fault.py` for separately built deterministic fault checkpoints and actual cleanup checks, `integration.py` for previous lifecycle/application consumer compatibility, `bench.py` for matched external R23-F comparison. Python is external fixture/layout and verification tooling only. No compiler/assembler.
