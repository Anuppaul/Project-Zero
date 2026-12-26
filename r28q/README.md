# R28-Q · Coherent unified DBES lab delivery
[Research](../research/R28-Q.md) · [ABI](ABI.md) · [dependency boundary](DEPENDENCIES.md) · [plan](PLAN.md)

One flat deterministic release-set manifest links the existing detached control, overlay and launch planes. No new enclosing archive or duplicate payload commitment. Materialize the 16 exact source members (652,911 file bytes including manifest) from a trusted checkout. The only new delivered native runtime executable is the static 13,032 B direct-byte dispatcher. The three old archives and six native bootstraps retain their exact identities.

## Clean installation
From a trusted checkout, independently verify the identities in dist/BOOTSTRAP.json and the source pins. External build tooling (not installed runtime):
 
    python3 -B r28q/delivery.py assemble /path/to/new-private-release
    python3 -B r28q/delivery.py verify /path/to/new-private-release

Use an existing empty private 0700 administrative parent outside the release directory. Run in a subshell with the two opened descriptors:

    (
      set -e
      exec 3<"$admin" 4<"$release"
      ./r28q/dbes-release-run verify
      for plane in control overlay launch; do
        ./r28q/dbes-release-run "$plane-admit"
        ./r28q/dbes-release-run "$plane-stage"
        ./r28q/dbes-release-run "$plane-publish"
        ./r28q/dbes-release-run "$plane-inspect"
      done
    )

These shell commands are an operator recipe, not delivered runtime orchestration. Each command performs native full-set admission and native downstream execution of sealed bytes. Failure can leave independently recoverable staged/published planes; inspect/inventory and original ABI guards before manual recovery, never delete blindly. No claim of three-domain atomic install.

Once installed, use the exact R28-L dispatcher for payload stage/activation under R28-H lab authority, and exact installed R28-O optional launcher for CLI/MCP as in R28-P. No auto-activation, no private keys in delivery. `./r28q/verify.sh` reproduces the artifacts, test CSVs and prior R28-P suite.
