# Research profile

**Can an AI model deliver the same working desktop application with fewer total tokens and in less time by writing executable bytes directly?**

Project Zero studies the cost of producing software. The first specimen is a native addition calculator with two input fields, error handling and a reset button. Requiring a GUI makes integration with the platform part of the task.

## What counts as success

1. Compare total tokens consumed per accepted application, including unsuccessful trials.
2. Compare model request time and elapsed time to a validated application separately.
3. Hold user-visible behavior constant. Publish pass rates and correction counts so failures remain visible.

Report improvements separately. Faster generation with more tokens is a trade-off. A lower pass rate requires explicit qualification. The size of an ELF file gives no measurement of model usage.

## Scope and limitations

The direct arm supplies all file bytes including loader metadata. The operating system and existing libraries provide loading and widgets. An independent verifier may inspect bytes and run tests. An instruction generator, address fixer or prebuilt executable template changes the experiment and must be evaluated separately.

[PZ-001](experiments/PZ-001.md) demonstrates a working artifact. Its development was exploratory. There is no complete token trace, comparative result, claim of priority or evidence of generalization to other models or platforms.

[Study design](METHODOLOGY.md) · [Publication policy](research/README.md) · [Roadmap](ROADMAP.md)
