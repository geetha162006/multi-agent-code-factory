import argparse, json, sys
from dotenv import load_dotenv
from app.pipeline import Pipeline
from app.persistence import Store

def main():
    load_dotenv()
    parser=argparse.ArgumentParser(prog="brd2code", description="Three-agent BRD-to-code pipeline")
    sub=parser.add_subparsers(dest="command", required=True)
    run=sub.add_parser("run"); run.add_argument("--brd", required=True); run.add_argument("--proceed-with-issues", action="store_true")
    run.add_argument("--auto-approve", action="store_true")
    show=sub.add_parser("show"); show.add_argument("--run-id", required=True)
    trace=sub.add_parser("trace"); trace.add_argument("--run-id", required=True)
    sub.add_parser("runs")
    args=parser.parse_args()
    store=Store()
    if args.command=="run":
        report=Pipeline(store=store).run(args.brd, args.proceed_with_issues, args.auto_approve)
        if report.get("status") not in {"completed"}: sys.exit(1)
    elif args.command=="show":
        row=store.get(args.run_id)
        if not row: print("Run not found"); sys.exit(1)
        print(json.dumps(row, indent=2))
    elif args.command=="trace":
        row=store.get(args.run_id)
        if not row: print("Run not found"); sys.exit(1)
        reqdata=json.loads(row["requirements_json"] or "{}")
        statuses=json.loads(row["report_json"] or "{}").get("requirement_status", {})
        print("Requirement | Type | Statement | Status")
        print("---|---|---|---")
        for r in reqdata.get("requirements",[]):
            print(f'{r["requirement_id"]} | {r["type"]} | {r["statement"]} | {statuses.get(r["requirement_id"],"unverified")}')
    elif args.command=="runs":
        for r in store.list_runs(): print(f'{r["run_id"]}  {r["status"]:16} {r["brd_file"]}  {r["started_at"]}')
if __name__=="__main__": main()
