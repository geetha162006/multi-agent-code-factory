# Design decisions

1. **Sequential Python orchestration** rather than LangGraph or autonomous tool loops: the assignment specifies a fixed pipeline.
2. **Provider-agnostic `init_chat_model`** configured by `LLM_MODEL`.
3. **Pydantic structured output** for all three LLM stages.
4. **SQLite** via the Python standard library to keep local setup simple.
5. **Subprocess + timeout** for test execution. This is not strong isolation; a hardened OS/container sandbox remains necessary.
6. **MVP scope**: simplified relational persistence and no full golden-set evaluator yet. These gaps are disclosed in README rather than claimed as complete.
