# R28-BE — End-to-end native stored supervised resync qualification

Qualification milestone, no new runtime binary. Exercises the unchanged
native R28-AN, AS, AT, AU, AV, AW, AZ, BA, BB, BC and BD components
(including embedded native child images). Python is strictly external
test/oracle orchestration, not an installed or delivered application
runtime. No compiler/assembler, no new nested receipt format.

16 actual private Xorg workflows: summary and profile, each with clean
run, uncertain GUI publication, first-envelope prelink or postlink
sync failure, supervised-envelope prelink or postlink sync failure,
final resync sync failure or final resync SIGKILL. Every workflow
passes actual busy (exit 10) and final successful (exit 0) outcomes
through both native supervisors, independent verifiers, publishers,
stored inspectors and resync paths: 32 actual outcome chains.
No hand-built historical receipt substitutes. Explicit fresh admission
and retry after uncertainty, no automatic recovery loop. Duplicate
no-replace at each publication tier, cross-context and wrong expected
identity refusal before sync, exact target and receipt bytes, selected
metadata preservation, no extra names, actual lease probes.

See [workflow](WORKFLOW.md), [test](workflow.py), [results](workflow.txt).
Run ./r28be/verify.sh in the existing private lab. --new-only skips the
frozen regression; --require-external exits 3 after bounded checks.
Cloud qualification only: no physical durability, provenance, hosted,
owner accessibility or production certification. Existing 2,993 external
acceptance baseline remains unchanged.
