# R23-K-D plan
Frozen parent c35296dcf9fbb6311964b7ce6f530b6da853077e. Compare against frozen independent KA/KB/KC binaries (not Python startup).
Hypothesis: one native CLI shares parser, verifier, admission and publisher, removing duplicated executable bytes without losing any declared native behavior.
Acceptance: exact native CLI parity, old/new pointer and scratch behavior, real crash checkpoints across activate/recover/rollback, interoperation with unchanged J-C, strict argument/generation refusal, all prior suites against consolidated runtime, reproducible bytes and matched wall/CPU/RSS/footprint. Keep prior native artifacts and external signed staging separate.
