# Evaluation report template

## Environment
- Python:
- OS:
- LLM provider/model:
- Package lock hash:
- Date:

## Smoke tests
- [ ] `pytest` passes offline.
- [ ] Sample BRD parses.
- [ ] All three agents return schema-valid output.
- [ ] Generated code passes static validation.
- [ ] Generated tests run and produce JUnit XML.
- [ ] Requirement statuses are computed from actual outcomes.

## Known gaps
The current project does not implement the assignment's full 6–10-example golden-set evaluator or all metrics. Do not report evaluation metrics until the evaluator is implemented and executed. Record failures and limitations honestly.
