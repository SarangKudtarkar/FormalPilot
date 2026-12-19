# FormalPilot

![FormalPilot Workflow](images/FormalPilot_Workflow.png)

FormalPilot is a separate workspace for an AI-assisted RTL formal-verification
orchestrator. It adopts the existing `hw-ci-platform` agent's integration
pattern: Gemini via `google-genai`, Pydantic validation, explicit function
schemas, and a bounded agent/tool loop with an allowlisted dispatcher.

<p align="center">
  <img
    src="images/FormalPilot_Diagnosis.png"
    alt="FormalPilot Diagnosis"
    width="100%"
    style="max-height: none;"
  />
</p>

## Bootstrap

```bash
cp .env.example .env
# Edit .env and set GEMINI_API_KEY
python -m venv .venv
source .venv/bin/activate
pip install -e '.[api,test]'
formalpilot doctor
```

The setup script creates this workspace, installs common system tools on
Debian/Ubuntu when enabled, and optionally clones the two reference/data
repositories. It does **not** implement a complete agent, generate properties,
run proofs, or guarantee that any RTL design is correct.

## Intended architecture

1. **Gemini agent** — use `GEMINI_API_KEY` and `GEMINI_MODEL`; follow the
   reference project's explicit function-calling approach.

![FormalPilot Setup](images/FormalPilot_Check.png)

2. **Validated contracts** — validate final structured results with Pydantic.
3. **Allowlisted tools** — expose narrowly scoped RTL inspection, property
   checking, formal execution, and counterexample-reading functions. Model
   output must never be executed as arbitrary shell commands.

![FormalPilot Verify](images/FormalPilot_Verify.png)
   
4. **Formal backend** — keep the backend hybrid/extensible, initially targeting
   Yosys + SymbiYosys with Z3 and Boolector, with other engines added behind a
   common adapter.
5. **Evidence** — preserve tool logs, generated harnesses, proof status, and
   counterexample traces for reproducibility.





The agent loop should have a strict maximum call count (initially two, matching
the reference project's bounded approach), explicit tool schemas, and a
Pydantic-validated terminal result. Increase the bound only with tests and
clear termination rules.

## Repository layout

- `src/formalpilot/agent/` — Gemini client, Pydantic contracts, tool boundary
- `src/formalpilot/formal/` — future formal-engine adapters
- `src/formalpilot/rtl/` — future RTL parsing and inspection
- `references/hw-ci-platform/` — reference project clone
- `datasets/formal_blocks/` — RTL dataset clone

## Limitations
1. Incomplete End-to-End Automation: The repository does not yet provide a fully automated RTL formal-verification workflow, including property generation and proof execution.

2. Limited AI Agent Capabilities: The agent uses a bounded execution loop, which may restrict complex multi-step verification tasks.

3. Dependence on RTL Specifications: The quality of generated verification properties depends on the completeness and accuracy of the provided design specifications.

4. Formal Verification Scalability: Verifying large or complex RTL designs may require significant computational resources and longer execution times.

5. Limited Validation and Benchmarking: The project needs broader testing across different RTL designs and verification scenarios to establish its reliability and effectiveness.
