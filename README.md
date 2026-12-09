# FormalPilot

FormalPilot is a separate workspace for an AI-assisted RTL formal-verification
orchestrator. It adopts the existing `hw-ci-platform` agent's integration
pattern: Gemini via `google-genai`, Pydantic validation, explicit function
schemas, and a bounded agent/tool loop with an allowlisted dispatcher.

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
2. **Validated contracts** — validate final structured results with Pydantic.
3. **Allowlisted tools** — expose narrowly scoped RTL inspection, property
   checking, formal execution, and counterexample-reading functions. Model
   output must never be executed as arbitrary shell commands.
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

## Security and configuration

Never commit `.env`. Keep tool functions allowlisted and validate arguments
before invoking tools. Run formal tools in a controlled working directory and
apply timeouts/resource limits when execution support is implemented.
