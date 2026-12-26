# SDK functional acceptance plan

After R25-G bounded Core acceptance and R28-E/R29-D release lab evidence,
prioritize the SDK rather than incremental release manager variants. Existing
production trust requirements remain open and are not waived. Physical Ubuntu
and physical durability testing remain owner-side acceptance; hosted client
access is an independent prerequisite. Defer C comparisons and optimization
until functional DBES acceptance.

| Gate | Bounded acceptance | Status |
|---|---|---|
| R26-A | Stable catalog, ABI and selection | Lab verified |
| R26-B | Native file I/O, time and wait primitives | Lab verified |
| R26-C | Independent storage/local-network integration | Lab verified |
| R26-D | Reusable strict UTF-8 scalar counting | Lab verified |
| R26-E | Reusable geometry, drawing and widget state primitives; independent GUI consumer | Lab verified |
| R26-F | Reusable application resource and lifecycle interfaces; independent multi-component application | Lab verified |
| R26-G | Versioned integrated SDK kit, clean build and regression acceptance with independent applications | Lab verified |

**7/7 bounded lab gates verified at R26-G.** [Integrated kit 1.1.0-lab.1](R26-G.md) passes 4,693 prior regression and 468 integrated case groups per final sequence. These gates are bounded lab deliverables, not a universal SDK completeness claim. The next R27-B target is model-neutral authoring integration for this current kit while retaining the prior eleven-entry R27-A contract.
Prior R24-D GUI app, R27-A AI interfaces and R28/R29 release evidence are
retained. Explicitly record supported interfaces and blocked physical,
production and hosted gates. Review missing capabilities before freezing the
final SDK acceptance; do not infer 100% from milestone count alone.
