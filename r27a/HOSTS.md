# Host compatibility status
| Interface | Evidence | Status |
|---|---|---|
| Direct Python CLI, no MCP/site packages | Actual subprocess with python -S; build, inspect, repair, save, refusals | Lab verified |
| MCP SDK 1.29.0 local stdio client | Actual initialize/list/call including legacy compatibility; exact native build, patch, save and diagnostics | Lab verified |
| Other compatible local MCP clients | Generic stdio config only, no actual client-specific run | Unverified |
| ChatGPT/Codex/Claude hosted integration | No hosted provider API or client-specific protocol invocation in this milestone | Unverified |
| Desktop clients, Ollama, other provider-specific tool APIs | No actual host run | Unverified |

The model-neutral byte protocol is not a provider certification. The assistant authored literal fixture bytes in this development session; the local protocol client sent retained explicit records, not autonomous model API generation. No model token measurements, generation timing or credential collection. No external APIs required for the direct CLI or local MCP test. Actual hosted/desktop access is required for corresponding acceptance, which remains open; proceed with independent GUI development in parallel with the *roadmap*, not as a claim of full integration.
