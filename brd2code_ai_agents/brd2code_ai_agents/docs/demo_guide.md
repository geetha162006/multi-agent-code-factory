# 10-minute demo guide

1. Show `data/sample_brds/order_discount.md` and explain the Interface contract.
2. Point out the three agent classes in `app/agents.py`.
3. Run `brd2code run --brd data/sample_brds/order_discount.md`.
4. Explain the extracted REQ IDs and source quotes.
5. Review the generated `solution.py` before approving execution.
6. Show pytest's real outcomes and the computed requirement status.
7. Open `runs/<run_id>/final_report.json`.
8. Demonstrate `brd2code runs`, then use `show` and `trace` with the printed UUID.
9. Discuss the safety boundary: subprocess timeout is not a hardened sandbox.
10. Be transparent about missing full golden-set evaluation and persistence enhancements.
