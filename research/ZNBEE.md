# Zero Native Binary Execution Engine (ZNBEE)

Architecture decision and acceptance plan for Zero Browser, starting with [v36](R44-AE6.md). This document specifies the target. Each version's evidence report defines the subset actually delivered.

## Purpose and invariants

The browser accepts JavaScript as untrusted source. It must preserve ECMAScript behavior, the document's authority and the ability to run with a small memory budget. The existing Zero OS application boundary and native SDK stay in place. No host language, assembler, compiler or external JavaScript engine participates in guest execution. Literal instruction bytes, labels, relocation and package layout remain reviewable. External tools may sign, stage test origins and compare results against reference engines.

Keep compatible paths during migration. Prefer a bounded error before observable execution when syntax or resources cannot be handled. Never re-run a script on a different engine after it mutates state. Report unsupported syntax separately from a policy refusal, resource exhaustion and a JavaScript exception. Preserve the existing passive view for pages whose active behavior cannot be guaranteed. A rendered interstitial cannot satisfy a search results test.

## Data and control flow

1. The loader binds response bytes to a document, URL, encoding, origin, policy set and navigation generation. Enforce CSP before execution, including nonce, source, module, dynamic evaluation and inline handler rules. Keep report-only observations separate. Never infer authorization from parsing success.
2. A bounded scanner consumes UTF-8 and records source offsets. The complete front end must distinguish script, module and function contexts, track line terminators and lexical goals for regex, division and template literals, check early errors, support automatic semicolon insertion and reject truncated input. Declarations populate environment descriptors before statements become runnable.
3. Lower accepted forms to typed records with explicit operand order, stack effects and limits. Prove stack shape, argument availability, target bounds and budget before dispatch. Records carry indexes or values. Only immutable signed code chooses routine addresses. Share verified operations across documents and keep mutable values per realm.
4. Execute through prebuilt x86-64 routines. A record walker is an interpreter even when handwritten in machine code. Specialize common, side-effect-free shapes by selecting fixed signed routines. Fall back only before observable work, with the same input and type guards. Preserve overflow, coercion, exceptions, property order, negative zero and NaN in the complete implementation. Reject unsupported values in bounded profiles.
5. Commit DOM updates through the current browser transaction. Queue microtasks after synchronous work and preserve script ordering, event cancellation and navigation invalidation. Yield at budget boundaries without duplicating callbacks. Browser APIs use explicit handles to the SDK, never page-selected host pointers.

## Components and ownership

| Component | Owns | Contract |
|---|---|---|
| Browser loader | Response, integrity, origin, CSP | Grant only the requested action for this document |
| Front end | Token cursor, parse stack, source locations | Bounded spans and validated syntax before publication |
| Record store | Function bodies, kind, counts, operands | Private NX memory with checked handles and versioned layouts |
| Realm | Global, environment chain, prototypes, intrinsics | No cross-document retention or implicit authority |
| Execution | Values, call frames, completions, counters | Correct scope, receiver, return and throw semantics |
| Memory manager | Pool leases, tracing, quotas | Trace live handles and reclaim at safe points |
| Native operations | Immutable routine bytes and relocation metadata | Checked direct entry points inside signed RX |
| Event loop | Tasks, promises, timers, module graph | Ordered dispatch and cancellation on teardown |
| DOM and SDK | Nodes, pixels, network, input, storage | Enforce origin and capability checks on every edge |

A general closure captures a binding, with one shared cell for each mutable lexical binding. Escape analysis may copy a primitive only where it cannot change. A returned function must retain every live parent it uses. Each call gets distinct argument slots. Full object support requires own-property descriptors, prototype lookup, setters, receiver identity and cyclic graph tracing. A moving collector additionally needs complete root maps and reference updates. Begin with the existing nonmoving pool and measure before adding generations.

## DBES and executable memory

At image construction, group literal native operations in a component with versioned entry metadata. Resolve relative references after final placement, independently check their destinations, include the bytes in the package manifest and verify the expanded RX in the installed guest. Mutable source, captures and computed values stay NX. The [R42 resident builder](../os42/README.md) is an OS image builder with its own authority. Browser records have no access to its installation or TPM operations. Using the component placement model alone does not establish a self-hosted browser build.

Runtime machine-code generation would be a compiler. Keep this optional and disabled unless explicitly selected. Any future tier needs an OS-mediated publish operation, validation of a closed instruction set and control flow, no writable alias of executable pages, revocable code leases, bounded caches, invalidation on realm changes and a tested return to ordinary execution. Never treat page bytes as executable instructions. Compare this tier against prebuilt routines on low-memory hardware before adopting it.

## Migration and release gates

| Gate | Evidence required for full acceptance |
|---|---|
| AF1 | Component ABI, deterministic DBES placement, verified linkage, signed installation, live RX and teardown. Track resident builder integration separately. |
| AF2 | Complete ECMAScript front end with positive and negative syntax suites, lexical goals, early errors and module grammar |
| AF3 | Validated semantic records and native operations across all supported types, with differential tests and exhaustion cases |
| AF4 | Objects, prototypes, lexical environments, escaping closures, mutation, shadowing, exceptions and GC stress |
| AF5 | Specialized native execution with type guards, exact fallback, equivalence tests and measured costs. Report dynamic code generation separately. |
| AF6 | Dynamic growth, complete root tracing, recovery on allocation failure and long-running memory measurements |
| AF7 | Modules, promise jobs, async functions, timers and event ordering under cancellation and navigation |
| AF8 | DOM, browser APIs, origin isolation, CSP and dynamic evaluation compatibility |
| AF9 | Pinned Test262 and Web Platform Tests with full denominators, exclusions, failures and timeouts |
| AF10 | Real websites, visible results and click-through, regression, startup, latency, peak memory and low-end hardware evidence |

## Validation and rollback

Use identical source and inputs for differential checks. Save failing seeds and compare final values, exceptions, state transitions and policy effects. Include negative controls and repeated navigation. Measure cold load and repeated calls separately, distinguish host timing from guest timing and publish the test environment. QEMU TCG with swtpm 2.0 covers functional behavior only. Physical TPM, KVM, power loss and endurance are distinct qualifications. Keep the previous signed version and its reproducible tests intact. Roll back via authorized package lifecycle operations, retaining anti-replay checks. Never downgrade an installed user's policy or rewrite their data for an experiment.
