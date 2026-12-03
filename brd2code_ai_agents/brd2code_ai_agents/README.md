# BRD-to-Code AI Agent — Three-agent LangChain project

This project implements the core assignment workflow as three specialised LLM agents:
1. **BRD Analysis Agent** — extracts requirement statements, evidence quotes, issues, and the public interface.
2. **Coding Agent** — generates `solution.py` from validated requirements and interface.
3. **Testing Agent** — generates requirement-linked pytest cases without seeing the generated implementation.

A deterministic pipeline validates outputs, runs pytest in a subprocess, computes requirement statuses from JUnit XML, and stores run artifacts in SQLite. This is a practical starter implementation, not a claim that every rubric item in the full assignment is complete; see **Limitations**.

## Requirements
- Python 3.11+
- An LLM provider supported by LangChain structured output
- API key for the selected hosted provider, or a configured local Ollama model

## Quick start (Windows PowerShell)
```powershell
cd brd2code_ai_agents
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[openai,dev]"
Copy-Item .env.example .env
notepad .env
```
Set `OPENAI_API_KEY` and `LLM_MODEL=openai:gpt-4o-mini` in `.env`, then:
```powershell
brd2code run --brd data/sample_brds/order_discount.md
```
Review `solution.py` shown in the console and type `y` to execute generated tests. To bypass the prompt only for BRDs inside `data/`:
```powershell
brd2code run --brd data/sample_brds/order_discount.md --auto-approve
```
Do not use `--auto-approve` for arbitrary external files.

## Alternative providers
Install one provider extra and configure `LLM_MODEL`:
- OpenAI: `pip install -e ".[openai]"`, `LLM_MODEL=openai:gpt-4o-mini`
- Google: `pip install -e ".[google]"`, `LLM_MODEL=google_genai:gemini-2.5-flash`, set `GOOGLE_API_KEY`
- Anthropic: `pip install -e ".[anthropic]"`, `LLM_MODEL=anthropic:claude-3-5-haiku-latest`, set `ANTHROPIC_API_KEY`
- Ollama: `pip install -e ".[ollama]"`, start Ollama and pull a structured-output-capable model, e.g. `ollama pull qwen2.5-coder:7b`, set `LLM_MODEL=ollama:qwen2.5-coder:7b`

## CLI
```text
brd2code run --brd PATH [--proceed-with-issues] [--auto-approve]
brd2code show --run-id UUID
brd2code trace --run-id UUID
brd2code runs
```
Each run writes `runs/<run_id>/final_report.json`; code and test files are also written to that run folder. SQLite defaults to `./brd2code.sqlite3`.

## Run the project's tests (offline, no API key)
```powershell
pip install -e ".[dev]"
pytest
```

## Architecture
```mermaid
flowchart LR
    CLI --> Parser
    Parser --> Analyst["Agent 1: BRD Analysis"]
    Analyst --> Gate["Pydantic + traceability validation"]
    Gate --> Coder["Agent 2: Coding"]
    Coder --> Static["AST/import checks"]
    Static --> Tester["Agent 3: Testing (no code access)"]
    Tester --> Approval["Human approval"]
    Approval --> Runner["pytest subprocess + JUnit XML"]
    Runner --> Report["Requirement status + JSON report"]
    Report --> SQLite
```

## Important safety note
The executor uses a separate process, temporary working directory, a timeout, and a minimal environment. **This is not a hardened sandbox**: subprocess execution alone does not prevent all filesystem, network, or resource access. Run only in a disposable VM/container with no secrets when testing untrusted model-generated code. A production-grade sandbox would need OS-level isolation (container with restricted capabilities, seccomp/AppArmor, no network, resource limits).

## Limitations against the full assignment specification
This repo provides a useful working MVP, but is not a full 100%-rubric implementation yet:
- retry budgets, call accounting and raw LLM call persistence are not fully implemented;
- SQLite schema is simplified and does not persist every artifact in separate relational tables;
- `show` retrieves the stored run row; `trace` currently reports requirement status but not complete code/test links;
- golden-set evaluation and its full metric suite are not implemented;
- structured JSON logging, package/git metadata capture, and comprehensive import/side-effect checks need extending;
- testing relies on the configured LLM provider for pipeline runs; only the project's own unit tests run offline.

The generated code is never considered verified just because the LLM says so. The pipeline uses actual pytest/JUnit results, but always inspect the output and treat any run as evidence limited to its generated tests.
