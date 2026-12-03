# WO-M3 declaration inventory

License: CC0. Inspection scope: the four implementation targets, not an exhaustive census of the JinnZ2 ecosystem. No repository is inferred to lack assignments merely because its authoritative declaration was not established.

| Repository | Pinned post-v0.3 main | Inspected workflow |
|---|---|---|
| JinnZ2/JinnZ2 | dd85ced4ffe53bd5da705c60e17741b427328757 | .github/workflows/agent-preflight.yml |
| JinnZ2/Simulators | 9ffcc26d8a796915d2afce2ccb1270bc86a58eec | .github/workflows/agent-preflight.yml |
| JinnZ2/AI-Consciousness-Sensors | 13fbc9d328e4a7180939c02e205873e35ffda017 | .github/workflows/agent-preflight.yml |
| JinnZ2/method-layer | f3dcbfe0f1612d77c6c762b3000c48518c15b1f2 | .github/workflows/agent-preflight.yml |

OBSERVED: All four pinned workflows pass `${ID_REGEX:-}` and `${ID_ASSIGN_REGEX:-}` to the legacy reference/assignment interfaces. Their preflight step explicitly sets GH_TOKEN, not either ID variable. The files are byte-identical at these pins. This is source inspection, not acquisition of effective GitHub Actions runtime environment values.

VOID in every target: effective runtime ID patterns; authoritative assignment-bearing scope; structural and semantic extraction rules; normalization; cardinality; relocation authorization boundary; authorized actors/records; retention/reuse permission; shared cross-repository namespace; authoritative declaration path; NOT_CONFIGURED merge effect. No new real declaration or authority source is installed by WO-M3.

The new opt-in declaration path is an interface, not an adopted authoritative location. A user must explicitly supply a trusted-base declaration after the relevant policy decisions exist. Synthetic `.fixture/assignment-declarations.json` and SYNTH-AUTH-ISOLATED are isolated test inputs only. Existing workflows are unchanged and will not silently opt in.

Coverage: COMPLETE for reading the four named workflow files at the listed pins; PARTIAL for ecosystem-wide repository declaration discovery; NOT_ACQUIRED for effective runtime configuration. This inventory extends the design's earlier pinned observations to the implementation bases without promoting examples or reported invocations to authority.
