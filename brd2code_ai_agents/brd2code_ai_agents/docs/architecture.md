# Architecture

The pipeline is deliberately sequential, not an autonomous agent loop.

- Parser: validates file extension, UTF-8, empty content and 3,000-word limit; splits Markdown headings; hashes source.
- Agent A: extracts requirements, interface and issues into Pydantic structures.
- Gate: assigns deterministic requirement IDs, verifies quotes, checks interface and requirement types.
- Agent B: generates a standard-library-only Python module and requirement mapping.
- Static validator: parses the code and checks required functions, parameters, imports and requirement mapping.
- Agent C: generates pytest cases from requirements/interface only.
- Executor: asks for approval and executes tests in a subprocess with timeout.
- Reporter: parses JUnit outcomes and computes verified/failed/unverified status.
- Store: persists run state and artifacts in SQLite.

The execution subprocess is not a security sandbox. Use a disposable environment for untrusted generated code.
